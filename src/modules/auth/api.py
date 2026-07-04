import asyncio
import hashlib
from copy import copy
from datetime import datetime

import strawberry
from src.helpers.data_class_input import LastLoginData
from src.helpers.others import data_class_from_dict, generate_reset_token, get_hashed_password
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import RecoverPasswordInput, PasswordUserInput
from src.helpers.strawberry_types import LoginResult, LoginError, LoginSuccess, TokenNode
from src.modules.users.services import UserBase
from src.setup.jwt_auth import generate_tokens, invalidate_refresh_token
from src.setup.ldap import LDAPManager, sync_user_to_ldap
from src.setup.mail import EmailService, MailType
from src.setup.redis import get_redis, store_reset_token, get_redis_data
from src.setup.setting import settings
from src.setup.security import LoginRequiredExtension, Info, RateLimiterExtension
from src.utils.mino_utils import generate_file_url


@strawberry.type
class AuthQuery:
    @strawberry.field(extensions=[RateLimiterExtension(times=3, seconds=560, endpoint='login')])
    async def login(self, username: str, password: str, info: Info) -> LoginResult:
        ldap_manager = LDAPManager()
        # ldap3 is blocking; run it in a thread so the event loop stays free
        validate_login = await asyncio.to_thread(
            ldap_manager.login_user, username, password, "Attempting to login to LDAP server...")
        if validate_login:
            if validate_login['status']:
                salutation = ""
                department = ""
                campus = ""
                user = await UserBase.get(validate_login['guid'])
                if user is None:
                    return LoginError(code=ResponseCode.FORBIDDEN, status=False, message="Please contact the system administrator.")

                if user.salutation:
                    salutation = user.salutation.name
                user_copy = copy(user)
                if user.user_type == 'staff':
                    department = user.staff.department.guid
                    user_copy.campus = user.staff.department.college.campus.code
                    campus = user.staff.department.college.campus.guid
                user_copy.salutation = salutation
                if user_copy.photo:
                    user_copy.photo = generate_file_url(user_copy.photo)
                validate_login['authorities'] = {}
                redis = await get_redis()
                data = {
                    'first_name': user.first_name,
                    'middle_name': user.middle_name,
                    'last_name': user.last_name,
                    'full_name': f"{user.first_name} {user.middle_name} {user.last_name}",
                    'username': user.username,
                    'guid': str(user.guid),
                    'id': user.id,
                    'email': user.email,
                    'department': department,
                    'campus': campus,
                    'phone_number': user.phone_number,
                    'user_type': str(user.user_type),
                    'authorities': await redis.get_all_user_authorities(str(user.guid))
                }

                existing_refresh_token = await redis.get(f"user:{user.guid}:refresh_token")

                if existing_refresh_token:
                    await invalidate_refresh_token(existing_refresh_token, redis)
                last_login_input = LastLoginData(**{
                    'guid': str(user.guid),
                    'last_login': datetime.now(),
                })
                await UserBase.save_records([last_login_input])
                tokens = await generate_tokens(data, redis)
                tokens_node = data_class_from_dict(TokenNode, tokens)
                violation_key = f"rate_limit:{hashlib.md5(info.context.get_client_ip.encode('utf-8')).hexdigest()}:{info.field_name}"
                await redis.delete(violation_key)
                return LoginSuccess(code=ResponseCode.SUCCESS, status=True,
                                    access_token=tokens_node.access_token,
                                    refresh_token=tokens_node.refresh_token,
                                    token_type=tokens_node.token_type,
                                    data=user_copy)
            else:
                return LoginError(code=ResponseCode.FORBIDDEN, status=False, message="Account Is Inactive")
        else:
            return LoginError(code=ResponseCode.UNAUTHORIZED, status=False, message="Invalid Username or Password")

    @strawberry.field(extensions=[RateLimiterExtension(times=3, seconds=560, endpoint='forgot_password')])
    async def forgot_password(self, email: str) -> Response[None]:
        ldap_manager = LDAPManager()
        validate_email = await asyncio.to_thread(ldap_manager.validate_ldap_username, email)

        if validate_email:
            if validate_email['status']:
                token = generate_reset_token(2000)
                guid = validate_email['guid']
                url = f'{settings.SITE_URL}/reset-password?guid={guid}&token={token}'
                body = (f"<p>Your welcome to MUST-SERVICES account, We are excited to have you on board. "
                        f"Now to proceed you need to set your password, please click the link below: </p><br>"
                        f"<a href='{url}'>Click here to set your password</a><br><br> "
                        f"<p>This link will expire in 5 minutes for security reasons.")
                save_token = await store_reset_token(guid, token)
                if save_token:
                    email_service = EmailService()
                    to_emails = [MailType(**{
                        "email": validate_email['email'],
                        "name": validate_email['full_name']
                    })]
                    context = {"name": validate_email['full_name'].upper(), "body": body}
                    await email_service.send_email(to_emails, "Password Recovery", context)
        return Response(
            code=ResponseCode.SUCCESS, status=False,
            message="Check your email. If the information provided matches, you will receive an email",
            data=None
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def unlock_session(self, password: str, info: Info) -> Response[None]:
        username = info.context.user.username
        ldap_manager = LDAPManager()
        validate_login = await asyncio.to_thread(
            ldap_manager.login_user, username, password, "Attempting to login to LDAP server...")
        if validate_login:
            if validate_login['status']:
                return Response(code=ResponseCode.SUCCESS, status=False, message="Session Unlocked", data=None)
            else:
                return Response(code=ResponseCode.FORBIDDEN, status=False, message="Account Is Inactive", data=None)
        else:
            return Response(code=ResponseCode.UNAUTHORIZED, status=False,
                            message="You have provided an invalid credential", data=None)


@strawberry.type
class AuthMutation:
    @strawberry.field(extensions=[RateLimiterExtension(times=30000, seconds=560, endpoint='recover_password')])
    async def recover_password(self, inputs: RecoverPasswordInput, info: Info) -> Response[None]:
        check_user_token = await get_redis_data('password_reset', inputs.guid)
        if not check_user_token:
            return Response(code=ResponseCode.UNAUTHORIZED, status=False,
                            message="Unknown request", data=None)
        if check_user_token['token'] != inputs.token:
            return Response(code=ResponseCode.UNAUTHORIZED, status=False,
                            message="Invalid token passed", data=None)

        user_info = await UserBase.get(inputs.guid)
        if not user_info:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Unknown user", data=None)
        pass_input = {
            "guid": user_info.guid,
            "password": get_hashed_password(inputs.password)
        }
        user_input = PasswordUserInput(**pass_input)
        user_data = await UserBase.save_records([user_input], info)
        if user_data:
            asyncio.create_task(sync_user_to_ldap(str(user_input.guid), 'update',
                                                  {"userPassword": user_input.password}))
            return Response(status=True, code=ResponseCode.SUCCESS,
                            message="Password updated Successfully, Login now", data=None)

        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                        message="Failed to Update New Password", data=None)
