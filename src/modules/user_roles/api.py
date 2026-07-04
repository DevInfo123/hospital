from uuid import UUID

import strawberry

from src.helpers.response import ResponseCode, OtherResponse, Response
from src.helpers.strawberry_input import AssignRoleToUserInput, UserRoleInput, PaginationInput
from src.helpers.strawberry_types import PaginationNode, UserRoleNode
from src.modules.roles.service import RoleBase
from src.modules.user_roles.service import UserRoleBase
from src.modules.users.services import UserBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class UserRoleQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_USER_ROLES'])])
    async def get_user_roles(self, user_guid: str) -> Response[PaginationNode[UserRoleNode]]:
        try:
            pagination = PaginationInput()
            user = await UserBase.get(user_guid)
            if user:
                where_content = {
                    "user_id": user.id,
                }
                result = UserRoleBase.get_multi_paginated(pagination=pagination,
                                                          search_columns=[],
                                                          search_node=PaginationNode[UserRoleNode],
                                                          fields_to_load=[],
                                                          where_content=where_content)
            else:
                return Response(
                    status=False,
                    code=ResponseCode.NOT_FOUND,
                    message="Role Not Found",
                    data=None)
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully User Role retrieved",
            data=result)


@strawberry.type
class UserRoleMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ASSIGN_ROLE_TO_USER'])])
    async def assign_roles_to_user(self, inputs: AssignRoleToUserInput, info: Info) -> Response[None]:
        try:
            user = await UserBase.get(str(inputs.user_guid))
            if user is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="User does not exist", data=None)
            roles = inputs.role_guids
            if len(roles) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="No roles provided", data=None)
            all_roles_permissions = {}

            new_role_request = [str(uuid) for uuid in roles]
            current_user_roles = await UserRoleBase.get_role_guids_assigned_to_user(user.id)
            missing_roles = list(set(current_user_roles) - set(new_role_request))
            if missing_roles:
                for r in missing_roles:
                    role = await RoleBase.get(r)
                    if role:
                        user_role = await UserRoleBase.is_exist({"user_id": user.id, "role_id": role.id})
                        if user_role:
                            delete_user_role = await UserRoleBase.delete(user_role, info)
                            if delete_user_role:
                                role_permission = {
                                    "role_guid": r,
                                    "permission_to_remove": None
                                }
                                await UserRoleBase.update_user_authorities([str(user.guid)], role_permission,
                                                                          "remove")
            for role_guid in inputs.role_guids:
                role = await RoleBase.get(str(role_guid))
                if role is None:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"'{str(role_guid)}' "
                                                                                         f"is not in role list", data=None)
                if await UserRoleBase.is_exist({'user_id': user.id, 'role_id': role.id}) is None:
                    input = UserRoleInput(
                        user_id=user.id,
                        role_id=role.id
                    )
                    save = await UserRoleBase.save_records([input], info)
                    if save:
                        role_permissions = await RoleBase.get_permissions_for_role(role.id)
                        all_roles_permissions[str(role_guid)] = role_permissions

            if all_roles_permissions:
                await UserRoleBase.update_user_authorities([str(user.guid)], all_roles_permissions)
            return Response(status=False, code=ResponseCode.SUCCESS,
                            message="User Roles Updated", data=None)
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Something went wrong", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['REMOVE_ROLE_TO_USER'])])
    async def remove_role_to_user(self, user_role_guid: UUID, info: Info) -> OtherResponse:
        try:
            check_guid = await UserRoleBase.get(str(user_role_guid))
            if not check_guid:
                return OtherResponse(status=False, code=ResponseCode.BAD_REQUEST,
                                     message="Entry does not exist")
            delete_user_role = await UserRoleBase.delete(check_guid, info)
            if delete_user_role:
                role_permission = {
                    "role_guid": check_guid.role.guid,
                    "permission_to_remove": None
                }
                await UserRoleBase.update_user_authorities([check_guid.user.guid], role_permission, "remove")
            return OtherResponse(status=True, code=ResponseCode.SUCCESS,
                                 message=ResponseCode.message(ResponseCode.SUCCESS))
        except Exception as e:
            return OtherResponse(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e))
