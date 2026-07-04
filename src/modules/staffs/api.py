import asyncio

import strawberry
from src.helpers.others import generate_random_password, generate_reset_token
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, StaffRegisterInput, FullUserInput, \
    FullStaffInput, UpdateUserInput
from src.helpers.strawberry_types import PaginationNode, StaffNode
from src.modules.countries.services import CountryBase
from src.modules.departments.services import DepartmentBase
from src.modules.marital_statuses.services import MaritalStatusBase
from src.modules.salutations.services import SalutationBase
from src.modules.staff_categories.services import StaffCategoryBase
from src.modules.staff_terms.services import StaffTermBase
from src.modules.staffs.services import StaffBase
from src.modules.users.services import UserBase
from src.setup.ldap import sync_user_to_ldap
from src.setup.mail import EmailService, MailType
from src.setup.redis import store_reset_token
from src.setup.security import Info, UserAuthExtension
from src.setup.setting import settings


@strawberry.type
class StaffQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFFS'])])
    async def get_staffs(self, pagination: PaginationInput) -> ResponseData[PaginationNode[StaffNode]]:
        try:
            search_columns = ['pfa_number', 'check_number', 'user.first_name', 'user.last_name', 'user.username']
            data = await StaffBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[StaffNode],
                relationships_to_join=["user"],
                fields_to_load=[],
            )
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFF'])])
    async def get_staff(self, guid: str) -> ResponseData[StaffNode]:
        try:
            data = await StaffBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)


@strawberry.type
class StaffMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_STAFF'])])
    async def register_staff(self, inputs: StaffRegisterInput, info: Info) -> Response[StaffNode]:
        try:
            user_input = inputs.user.__dict__
            staff_input = inputs.staff.__dict__
            country = await CountryBase.get(user_input['country_guid'])
            if country is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Country Selection",
                    data=None)
            user_input['country_id'] = country.id
            del user_input['country_guid']

            salutation = await SalutationBase.get(user_input['salutation_guid'])
            if salutation is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Salutation Selection",
                    data=None)
            user_input['salutation_id'] = salutation.id
            del user_input['salutation_guid']

            marital_status = await MaritalStatusBase.get(user_input['marital_status_guid'])
            if marital_status is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Marital Status Selection",
                    data=None)
            user_input['marital_status_id'] = marital_status.id
            del user_input['marital_status_guid']
            if not user_input['guid']:
                user_input['username'] = f"{user_input['first_name']}.{user_input['last_name']}".lower().replace(" ","")
            check_c = await StaffBase.is_exist({"check_number": inputs.staff.check_number})
            if not user_input['guid'] and check_c:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Staff with Check Number '{inputs.staff.check_number}' Already Exists",
                    data=None)
            else:
                if check_c and check_c.guid != inputs.staff.guid:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Staff with Check Number '{inputs.staff.check_number}' Already Exists",
                        data=None)

            check_pf = await StaffBase.is_exist({"pfa_number": inputs.staff.pfa_number})
            if not user_input['guid'] and check_pf:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Staff with Pf Number '{inputs.staff.pfa_number}' Already Exists",
                    data=None)
            else:
                if check_pf and check_pf.guid != inputs.staff.guid:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"-Staff with Pf Number '{inputs.staff.pfa_number}' Already Exists",
                        data=None)

            category = await StaffCategoryBase.get(str(inputs.staff.staff_category_guid))
            term = await StaffTermBase.get(str(inputs.staff.staff_term_guid))
            department = await DepartmentBase.get(str(inputs.staff.department_guid))
            if category is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Staff Category",
                    data=None)

            if term is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Term Category",
                    data=None)

            if department is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Invalid Department",
                    data=None)

            del staff_input['staff_term_guid']
            del staff_input['staff_category_guid']
            del staff_input['department_guid']
            staff_input['staff_term_id'] = term.id
            staff_input['staff_category_id'] = category.id
            staff_input['department_id'] = department.id
            staff_input['user_id'] = None
            staff_input['check_number'] = inputs.staff.check_number if inputs.staff.check_number else ""
            staff_input = FullStaffInput(**staff_input)

            if not user_input['guid']:
                get_password = generate_random_password()
                user_input['password'] = get_password['hashed_password']
                user_input['user_type'] = 'staff'
                message = f"{user_input['username']} password: {get_password['password']}"
                inputs = FullUserInput(**user_input)
                option = {"username", "email"}
            else:
                message = "Staff Account Updated"
                option = {"email"}
                inputs = UpdateUserInput(**user_input)

            user = await UserBase.save_records([inputs], info, option)
            if not user:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Failed to create User Account",
                    data=None)

            option = {'pfa_number', 'check_number'}
            staff_input.user_id = user.id
            staff = await StaffBase.save_records([staff_input], info, option)
            data = await StaffBase.get(str(staff.guid))
            asyncio.create_task(sync_user_to_ldap(str(user.guid), 'add' if not user_input['guid'] else 'update'))
            if not user_input['guid']:
                token = generate_reset_token(2000)
                guid = str(user.guid)
                url = f'{settings.SITE_URL}/reset-password?guid={guid}&token={token}'
                body = (f"<p>Your welcome to MUST-SERVICES account, We are excited to have you on board. "
                        f"Now to proceed you need to set your password, please click the link below: </p><br>"
                        f"<a href='{url}'>Click here to set your password</a><br><br> "
                        f"<p>This link will expire in 5 minutes for security reasons.")
                save_token = await store_reset_token(guid, token)
                if save_token:
                    email_service = EmailService()
                    to_emails = [MailType(**{
                        "email": inputs.email,
                        "name": f"{inputs.first_name} {inputs.last_name}"
                    })]
                    context = {"name": f"{inputs.first_name.upper()} {inputs.last_name.upper()}", "body": body}
                    await email_service.send_email(to_emails, "System Welcome Note", context)
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Failed",
                data=None)
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message=message,
            data=data)
