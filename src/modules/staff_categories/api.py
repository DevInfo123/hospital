import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, StaffCategoryInput
from src.helpers.strawberry_types import PaginationNode, StaffCategoryNode
from src.modules.staff_categories.services import StaffCategoryBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class StaffCategoryQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFF_CATEGORIES'])])
    async def get_staff_categories(self, pagination: PaginationInput) -> ResponseData[PaginationNode[StaffCategoryNode]]:
        try:
            search_columns = ['name']
            data = await StaffCategoryBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[StaffCategoryNode],
                relationships_to_join=[],
                fields_to_load=[],
            )
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFF_CATEGORY'])])
    async def get_staff_category(self, guid: str) -> ResponseData[StaffCategoryNode]:
        try:
            data = await StaffCategoryBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)


@strawberry.type
class StaffCategoryMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_STAFF_CATEGORY'])])
    async def register_staff_category(self, inputs: StaffCategoryInput, info: Info) -> Response[StaffCategoryNode]:
        try:
            option = {"name"}
            data = await StaffCategoryBase.save_records([inputs], info, option)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message=ResponseCode.message(ResponseCode.SUCCESS),
            data=data)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_STAFF_CATEGORY'])])
    async def delete_staff_category(self, guid: str, info: Info) -> Response[StaffCategoryNode]:
        try:
            data = await StaffCategoryBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await StaffCategoryBase.delete(data, info)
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
