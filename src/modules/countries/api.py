import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, CountryInput
from src.helpers.strawberry_types import PaginationNode, CountryNode
from src.modules.countries.services import CountryBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class CountryQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_countries(self, pagination: PaginationInput) -> Response[PaginationNode[CountryNode]]:
        try:
            data = await CountryBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[CountryNode],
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
    async def get_country(self, guid: str) -> Response[CountryNode]:
        try:
            data = CountryBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Country Retrieved Successfully",
            data=data
        )

@strawberry.type
class CountryMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_COUNTRY'])])
    async def register_country(self, inputs: CountryInput, info: Info) -> Response[CountryNode]:
        try:
            register = await CountryBase.save_records([inputs], info, {'name', 'code'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Country registered successful", data=register)
