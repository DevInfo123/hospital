import asyncio
import imghdr
import uuid
from io import BytesIO
from typing import List, Dict

from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.helpers.others import get_hashed_password, decode_base64
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import UserInput, FullUserInput, ChangePasswordInput, PasswordUserInput, \
    UpdateMyProfile
from src.helpers.strawberry_types import AccessTokenNode
from src.models import UserModel
from src.modules import ModuleBase
from src.setup.database import async_session_scope
from src.setup.jwt_auth import invalidate_refresh_token, check_refresh_token, create_access_token
from src.setup.ldap import LDAPManager, sync_user_to_ldap
from src.setup.redis import get_redis
from src.setup.security import Info
from src.utils.mino_utils import upload_file_to_mino, check_file_exists

ALLOWED_FILE_TYPES = ["jpeg", "png", 'jpg']
EXPECTED_ASPECT_RATIO = 35 / 45  # Approx. 0.777
ALLOWED_DEVIATION = 0.05  # Allow 5% tolerance
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB in bytes
MIN_WIDTH, MIN_HEIGHT = 300, 400
MAX_WIDTH, MAX_HEIGHT = 1200, 1600


class UserService(ModuleBase[UserModel, UserInput, UserInput]):

    async def change_password(self, inputs: ChangePasswordInput, info):
        """Change user password after verifying the old password against LDAP."""
        user = info.context.user
        ldap_manager = LDAPManager()
        # ldap3 is blocking; run it in a thread so the event loop stays free
        validate_login = await asyncio.to_thread(ldap_manager.login_user,
                                                 user.username, inputs.old_password,
                                                 "Attempting to Change Password")
        if validate_login:
            if not validate_login['status']:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="User account is blocked", data=None)
            user_info = await UserBase.get(str(user.guid))
            if not user_info:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Failed to change password", data=None)
            input1 = {
                "guid": user_info.guid,
                "password": get_hashed_password(inputs.new_password)
            }
            user_input = PasswordUserInput(**input1)
            user_data = await UserBase.save_records([user_input], info)
            if user_data:
                asyncio.create_task(sync_user_to_ldap(str(user_input.guid), 'update',
                                                      {"userPassword": user_input.password}))
                return Response(status=True, code=ResponseCode.SUCCESS,
                                message="Password Changed Successfully!", data=None)
            else:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Failed to update password", data=None)
        else:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Password Does not match!", data=None)

    @staticmethod
    async def get_user_data(data: dict, session: AsyncSession):
        stmt = select(UserModel).filter_by(**data)
        result = await session.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def save_user(input: FullUserInput, info: Info):
        async with async_session_scope() as session:
            created_by = None
            if info and hasattr(info.context, 'user') and info.context.user:
                created_by = info.context.user.id
            user_model = UserModel(
                first_name=input.first_name.lower(),
                middle_name=input.middle_name.lower() if input.middle_name else None,
                last_name=input.last_name.lower(),
                email=input.email.lower(),
                user_type=input.user_type.lower(),
                gender=input.gender.lower(),
                username=input.username.lower(),
                password=input.password,
                phone_number=input.phone_number,
                is_active=True,
                created_by=created_by,
                guid=str(uuid.uuid4())
            )
            session.add(user_model)
            await session.commit()
            await session.refresh(user_model)
            return user_model

    @staticmethod
    async def logout(refresh_token: str) -> bool:
        try:
            redis = await get_redis()
            await invalidate_refresh_token(refresh_token, redis)
            return True
        except Exception as e:
            print(e)
            return False

    @staticmethod
    async def refresh(refresh_token: str, info: Info) -> AccessTokenNode:
        try:
            redis = await get_redis()
            refresh_valid_data = await check_refresh_token(refresh_token, redis)
            if refresh_valid_data:
                username = refresh_valid_data.get('username')
                if username:
                    new_access_token = await create_access_token(refresh_valid_data)
                    return AccessTokenNode(access_token=new_access_token)
            return AccessTokenNode(access_token=None)
        except Exception as e:
            print(e)
            return AccessTokenNode(access_token=None)

    async def update_my_profile(self, update_input: UpdateMyProfile, info: Info) -> Response[None]:
        user = await self.get(update_input.guid)
        if not user:
            return Response(status=False, code=ResponseCode.NO_RECORD_FOUND, data=None,
                            message="User Does not Exists")
        if update_input.photo:
            decoded_file = decode_base64(update_input.photo)
            extension = imghdr.what("file_name", decoded_file)
            extension = "jpg" if extension == "jpeg" else extension
            if extension not in ALLOWED_FILE_TYPES:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                                message="Invalid file type. Only JPEG and PNG files are allowed.")

            img = Image.open(BytesIO(decoded_file))
            if img.size[0] * img.size[1] > MAX_FILE_SIZE:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                                message="Image size exceeds the maximum allowed size of 2MB.")

            aspect_ratio = img.width / img.height
            new_image_ration = aspect_ratio - EXPECTED_ASPECT_RATIO
            if abs(new_image_ration) > ALLOWED_DEVIATION:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                                message="Invalid image aspect ratio. Only square images are allowed eg. 350X450 px.")

            if img.width < MIN_WIDTH or img.height < MIN_HEIGHT:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                                message="Image dimensions are too small for a passport photo.")

            if img.width > MAX_WIDTH or img.height > MAX_HEIGHT:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                                message="Image dimensions are too large for a passport photo.")

            filename = ".".join([str(uuid.uuid4()), extension])
            user_profile_folder = f"users/{user.guid}/profile"
            file_path = f"{user_profile_folder}/{filename}"
            content_type = f"image/{extension}"
            if user.photo:
                check_file_exists(user.photo, True)
            update_input.photo = file_path
            upload_file_to_mino(file_path, decoded_file, content_type)
        else:
            update_input.photo = user.photo
        await UserBase.save_records([update_input], info)
        return Response(status=True, code=ResponseCode.SUCCESS, data=None,
                        message="User Profile Updated Successfully")

    @staticmethod
    async def get_users_by_ids(user_ids: List[int]) -> List[Dict]:
        """
        Resolve a batch of user ids to display info (id/guid/first_name/middle_name/last_name).

        This replaces the old get-created-by-key RabbitMQ RPC: mhcs/macs used
        to publish a request and block on a reply queue (up to 10s timeout);
        now it's a direct call since everything is one process/one DB.
        """
        if not user_ids:
            return []
        async with async_session_scope() as session:
            stmt = select(
                UserModel.id,
                UserModel.guid,
                UserModel.first_name,
                UserModel.middle_name,
                UserModel.last_name
            ).filter(UserModel.id.in_(user_ids))
            result = await session.execute(stmt)
            return [
                {
                    "id": row.id,
                    "guid": row.guid,
                    "first_name": row.first_name,
                    "middle_name": row.middle_name,
                    "last_name": row.last_name
                }
                for row in result.all()
            ]


UserBase = UserService(UserModel)
