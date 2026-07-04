from uuid import UUID

import strawberry

from src.helpers.response import Response, ResponseCode, ResponseData
from src.helpers.strawberry_input import PaginationInput, PermissionInput, AssignPermissionToRoleInput
from src.helpers.strawberry_types import PaginatedPermission, PermissionNode, PaginationNode
from src.modules.permissions.service import PermissionBase
from src.modules.role_permissions.service import RolePermissionBase
from src.modules.roles.service import RoleBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PermissionQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_ALL_PERMISSIONS'])])
    def get_all_permissions(self, pagination: PaginationInput) -> Response[PaginationNode[PermissionNode]]:
        try:
            result = PermissionBase.get_multi_paginated(pagination=pagination,
                                                        search_columns=['name', 'code', 'service'],
                                                        search_node=PaginatedPermission,
                                                        fields_to_load=[])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully Retrieve Permissions",
            data=result)

    @strawberry.field()
    async def get_user(self, guid: UUID) -> ResponseData[PermissionNode]:
        try:
            data = await PermissionBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return ResponseData(data)


@strawberry.type
class PermissionMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PERMISSION'])])
    async def register_permission(self, inputs: PermissionInput, info: Info) -> Response[PermissionNode]:
        try:
            inputs.code = inputs.name.replace(" ", "_").upper()
            option = {"name"}
            save = await PermissionBase.save_records([inputs], info, option)
            # Assign all permissions to Super Admin
            role = await RoleBase.is_exist({'code': 'SUPER_ADMIN'})
            if role:
                permission_guids = await PermissionBase.get_permission_guids()
                await RolePermissionBase.assign_permission_to_role(
                    AssignPermissionToRoleInput(role_guid=role.guid,
                                                permission_guids=[str(_permission) for _permission in
                                                                  permission_guids]))
            return Response(status=True, code=ResponseCode.SUCCESS, message=ResponseCode.message(ResponseCode.SUCCESS),
                            data=save)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)
