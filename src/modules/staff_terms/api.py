import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, StaffTermInput
from src.helpers.strawberry_types import PaginationNode, StaffTermNode
from src.modules.staff_terms.services import StaffTermBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class StaffTermQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFF_TERMS'])])
    async def get_staff_terms(self, pagination: PaginationInput) -> ResponseData[PaginationNode[StaffTermNode]]:
        try:
            search_columns = ['name']
            data = await StaffTermBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[StaffTermNode],
                relationships_to_join=[],
                fields_to_load=[],
            )
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_STAFF_TERM'])])
    async def get_staff_term(self, guid: str) -> ResponseData[StaffTermNode]:
        try:
            data = await StaffTermBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)


@strawberry.type
class StaffTermMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_STAFF_TERM'])])
    async def register_staff_term(self, inputs: StaffTermInput, info: Info) -> Response[StaffTermNode]:
        try:
            option = {"name"}
            data = await StaffTermBase.save_records([inputs], info, option)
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

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_STAFF_TERM'])])
    async def delete_staff_term(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await StaffTermBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await StaffTermBase.delete(data, info)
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
