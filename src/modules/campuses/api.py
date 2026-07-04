import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, CampusInput
from src.helpers.strawberry_types import PaginationNode, CampusNode
from src.modules.campuses.services import CampusBase
from src.setup.redis import save_data_to_redis
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class CampusQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_campuses(self, pagination: PaginationInput) -> Response[PaginationNode[CampusNode]]:
        try:
            data = await CampusBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[CampusNode],
                search_columns={'name', 'code'}
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Success",
            data=data
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_campus(self, guid: str) -> Response[CampusNode]:
        try:
            data = CampusBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Campus Retrieved Successfully",
            data=data
        )


@strawberry.type
class CampusMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_CAMPUS'])])
    async def register_campus(self, inputs: CampusInput, info: Info) -> Response[CampusNode]:
        try:
            c_input = inputs.__dict__
            register = await CampusBase.save_records([inputs], info, {'name', 'code'})
            if register:
                await save_data_to_redis('campuses', c_input)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Campus saved successful", data=register)
