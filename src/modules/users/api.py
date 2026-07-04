import asyncio
import hashlib

import strawberry

from src.helpers.others import generate_random_password
from src.helpers.response import Response, ResponseCode, ResponseData
from src.helpers.strawberry_input import PaginationInput, ChangePasswordInput, PasswordUserInput, UpdateMyProfile
from src.helpers.strawberry_types import PaginationNode, UserNode, AccessTokenNode
from src.modules.users.services import UserBase
from src.setup.ldap import sync_user_to_ldap
from src.setup.redis import get_redis
from src.setup.security import UserAuthExtension, Info, LoginRequiredExtension
from src.utils.mino_utils import generate_file_url


@strawberry.type
class UsersQuery:
    @strawberry.field(extensions=[UserAuthExtension(['VIEW_USERS'])])
    async def get_users(self, pagination: PaginationInput) -> Response[PaginationNode[UserNode]]:
        try:
            search_columns = ['first_name', 'last_name', 'email']
            result = await UserBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[UserNode],
                relationships_to_join=[],
                fields_to_load=[],
            )
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.INTERNAL_SERVER_ERROR,
                message="Failed to retrieve users",
                data=[])

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully Retrieve Users",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_USER'])])
    async def get_user(self, guid: str) -> ResponseData[UserNode]:
        try:
            data = await UserBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_my_information(self, guid: str) -> ResponseData[UserNode]:
        try:
            data = await UserBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_user_image_url(self, guid: str) -> Response[str]:
        try:
            data = await UserBase.get(guid)
        except Exception as e:
            print(e)
            data = None

        if data:
            if data.photo:
                url = generate_file_url(data.photo)
                return Response(status=True, code=ResponseCode.SUCCESS, message="User Image Url Retrieved",
                                data=url)

        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="No Any Profile image found", data="")

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def logout(self, refresh_token: str) -> Response[None]:
        if await UserBase.logout(refresh_token):
            return Response(status=True, code=ResponseCode.SUCCESS, message="Successfully logged out", data=[])
        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Failed to logged out!", data=[])

    @strawberry.field()
    async def refresh_token(self, refresh_token: str, info: Info) -> AccessTokenNode:
        return await UserBase.refresh(refresh_token, info)

    @strawberry.field()
    async def unblock_user(self, unblock_key: str, user_type: str, info: Info) -> Response[None]:
        if not unblock_key or user_type not in ['user', 'anonymous']:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Either unblock_key must be provided to unblock the user.",
                data=None
            )

        if user_type == 'user':
            user_key = f"violations:{unblock_key}"
        else:
            user_key = f"violations:{hashlib.md5(unblock_key.encode('utf-8')).hexdigest()}"

        redis = await get_redis()
        is_blocked = await redis.get(user_key)
        if not is_blocked:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="User is not currently blocked.",
                data=None
            )

        await redis.delete(user_key)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="User has been unblocked successfully.",
            data=None
        )


@strawberry.type
class UserMutation:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def change_password(self, inputs: ChangePasswordInput, info: Info) -> Response[bool]:
        try:
            return await UserBase.change_password(inputs, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Entry does not exist", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['RECOVER_USER_PASSWORD'])])
    async def recover_user_password(self, guid: str, info: Info) -> Response[bool]:
        try:
            user_info = await UserBase.get(guid)
            if not user_info:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="User does not exist", data=None)
            if not user_info.is_active:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="User account is inactive", data=None)
            new_password = generate_random_password()
            input1 = {
                "guid": user_info.guid,
                "password": new_password['hashed_password']
            }
            user_input = PasswordUserInput(**input1)
            user_data = await UserBase.save_records([user_input], info)
            if user_data:
                asyncio.create_task(sync_user_to_ldap(str(user_input.guid), 'update',
                                                      {"userPassword": user_input.password}))
                return Response(status=True, code=ResponseCode.SUCCESS,
                                message=f"Password for {user_info.first_name.capitalize()} "
                                        f"{user_info.last_name.capitalize()} updated, new password is:"
                                        f" {new_password['password']}", data=None)
            else:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Failed to update password", data=None)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Error Occurred", data=None)

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def update_my_profile(self, update_input: UpdateMyProfile, info: Info) -> Response[bool]:
        try:
            return await UserBase.update_my_profile(update_input, info)
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.FAILURE,
                message="Failed to Update User Image",
                data=None
            )
