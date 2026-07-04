import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.area_of_residences.input import AreaOfResidenceInput
from src.modules.area_of_residences.services import AreaOfResidenceBase
from src.modules.area_of_residences.type import AreaOfResidenceNode
from src.setup.security import Info,  UserAuthExtension, LoginRequiredExtension


@strawberry.type
class AreaOfResidenceQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_area_of_residences(self, pagination: PaginationInput) -> Response[PaginationNode[AreaOfResidenceNode]]:
        try:
            data = await AreaOfResidenceBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[AreaOfResidenceNode],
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
    async def get_area_of_residence(self, guid: str) -> Response[AreaOfResidenceNode]:
        try:
            data = AreaOfResidenceBase.get(guid)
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
class AreaOfResidenceMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_AREA_OF_RESIDENCE'])])
    async def register_area_of_residence(self, inputs: AreaOfResidenceInput, info: Info) -> (
            Response)[AreaOfResidenceNode]:
        try:
            register = await AreaOfResidenceBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Area Of Residence Saved successful",
                        data=register)
