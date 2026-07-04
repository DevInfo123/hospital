from uuid import UUID

import strawberry

from src.helpers.response import Response, ResponseCode, ResponseData, OtherResponse
from src.helpers.strawberry_input import AssignPermissionToRoleInput, RolePermissionInput, PaginationInput
from src.helpers.strawberry_types import RolePermissionNode, PaginationNode
from src.modules.permissions.service import PermissionBase
from src.modules.role_permissions.service import RolePermissionBase
from src.modules.roles.service import RoleBase
from src.modules.user_roles.service import UserRoleBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class RolePermissionQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_ROLE_PERMISSIONS'])])
    async def get_role_permissions(self, role_guid: str) -> Response[PaginationNode[RolePermissionNode]]:
        try:
            pagination = PaginationInput(limit=10000)
            role = await RoleBase.get(role_guid)
            if role:
                where_content = {
                    "role_id": role.id,
                }
                result = RolePermissionBase.get_multi_paginated(pagination=pagination,
                                                                search_columns=[],
                                                                search_node=PaginationNode[RolePermissionNode],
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
            message="Successfully Role Permissions",
            data=result)


@strawberry.type
class RolePermissionMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ASSIGN_PERMISSION_TO_ROLE'])])
    async def assign_permission_to_role(self, inputs: AssignPermissionToRoleInput, info: Info) -> Response[None]:
        role = await RoleBase.get(str(inputs.role_guid))
        if role is None:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Role does not exist", data=None)

        permissions = inputs.permission_guids
        if len(permissions) == 0:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="No permissions provided", data=None)

        updated_permissions = {}
        new_update = []
        new_permission_request = [str(uuid) for uuid in permissions]
        current_role_permissions = await RoleBase.get_permissions_for_role(role.id, True)
        missing_permissions = list(set(current_role_permissions) - set(new_permission_request))
        if missing_permissions:
            for p in missing_permissions:
                perm = await PermissionBase.get(p)
                if perm:
                    role_perm = await RolePermissionBase.is_exist({"permission_id": perm.id, "role_id": role.id})
                    if role_perm:
                        await RolePermissionBase.delete(role_perm, info)
        for permission_guid in inputs.permission_guids:
            permission = await PermissionBase.get(str(permission_guid))
            if permission is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"'{str(permission_guid)}' "
                                                                                     f"is not in permissions list",
                                data=None)
            role_permission = await RolePermissionBase.is_exist({'permission_id': permission.id, 'role_id': role.id})
            if role_permission is None:
                input = RolePermissionInput(
                    permission_id=permission.id,
                    role_id=role.id
                )
                await RolePermissionBase.save_records([input], info)
                new_update.append(input)
        if new_update or missing_permissions:
            role_permissions = await RoleBase.get_permissions_for_role(role.id)
            updated_permissions[str(role.guid)] = role_permissions
            all_uses_with_role = await UserRoleBase.get_all_users_assigned_to_the_role(role.id)
            await UserRoleBase.update_user_authorities(all_uses_with_role, updated_permissions)
        return Response(status=False, code=ResponseCode.SUCCESS,
                        message="Role Permissions Updated", data=None)

    @strawberry.field()
    async def remove_permission_to_role(self, role_permission_guid: UUID, info: Info) -> OtherResponse:
        check_guid = await RolePermissionBase.get(str(role_permission_guid))
        if not check_guid:
            return OtherResponse(status=False, code=ResponseCode.BAD_REQUEST,
                                 message="Entry does not exist")
        deleted_ob = await RolePermissionBase.delete(check_guid, info)
        if deleted_ob:
            all_users = await UserRoleBase.get_all_users_assigned_to_the_role(check_guid.role_id)
            role_permission = {
                "role_guid": check_guid.role.guid,
                "permission_to_remove": check_guid.permission.code
            }
            await UserRoleBase.update_user_authorities(all_users, role_permission, "remove")

        return OtherResponse(status=True, code=ResponseCode.SUCCESS,
                             message=ResponseCode.message(ResponseCode.SUCCESS))
