import strawberry

from src.helpers.response import Response, ResponseCode, ResponseData
from src.helpers.strawberry_input import PaginationInput, RoleInput
from src.helpers.strawberry_types import PaginatedPermission, RoleNode
from src.modules.roles.service import RoleBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class RoleQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_ALL_ROLES'])])
    def get_all_roles(self, pagination: PaginationInput) -> Response[PaginatedPermission]:
        try:
            result = RoleBase.get_multi_paginated(pagination=pagination,
                                                  search_columns=['name', 'code', 'service'],
                                                  search_node=PaginatedPermission,
                                                  fields_to_load=[])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully Retrieve Role",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_ROLE'])])
    async def get_role(self, guid: str) -> ResponseData[RoleNode]:
        try:
            data = await RoleBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return ResponseData(data)


@strawberry.type
class RoleMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_ROLE'])])
    async def register_role(self, inputs: RoleInput, info: Info) -> Response[RoleNode]:
        try:
            inputs.code = inputs.name.replace(" ", "_").upper()
            option = {"name"}
            save = await RoleBase.save_records([inputs], info, option)
            return Response(status=True, code=ResponseCode.SUCCESS, message=ResponseCode.message(ResponseCode.SUCCESS),
                            data=save)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_ROLE'])])
    async def delete_role(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await RoleBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await RoleBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None)
