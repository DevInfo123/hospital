import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.occupations.input import OccupationInput

from src.modules.occupations.services import OccupationBase
from src.modules.occupations.type import OccupationNode
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension


@strawberry.type
class OccupationQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_occupations(self, pagination: PaginationInput) -> Response[PaginationNode[OccupationNode]]:
        try:
            data = await OccupationBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[OccupationNode],
                search_columns={'name'}
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_occupation(self, guid: str) -> Response[OccupationNode]:
        try:
            data = OccupationBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )


@strawberry.type
class OccupationMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_OCCUPATION'])])
    async def register_occupation(self, inputs: OccupationInput, info: Info) -> Response[OccupationNode]:
        try:
            register = await OccupationBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Occupation Saved successful", data=register)
