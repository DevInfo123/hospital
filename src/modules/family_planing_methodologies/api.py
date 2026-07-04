import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.modules.family_planing_methodologies.input import FamilyPlaningMethodologyInput
from src.modules.family_planing_methodologies.services import FamilyPlaningMethodologyBase
from src.modules.family_planing_methodologies.type import FamilyPlaningMethodologyNode
from src.setup.redis import save_data_to_redis
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension
from src.helpers.strawberry_types import PaginationNode


@strawberry.type
class FamilyPlaningMethodologyQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_FAMILY_PLANING_METHODOLOGIES'])])
    async def get_family_planing_methodologies(self, pagination: PaginationInput) -> Response[PaginationNode[FamilyPlaningMethodologyNode]]:
        try:
            data = await FamilyPlaningMethodologyBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[FamilyPlaningMethodologyNode],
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_FAMILY_PLANING_METHODOLOGY'])])
    async def get_family_planing_methodology(self, guid: str) -> Response[FamilyPlaningMethodologyNode]:
        try:
            data = FamilyPlaningMethodologyBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Family Planing Methodology Retrieved Successfully",
            data=data
        )


@strawberry.type
class FamilyPlaningMethodologyMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_FAMILY_PLANING_METHODOLOGY'])])
    async def register_family_planing_methodology(self, inputs: FamilyPlaningMethodologyInput, info: Info) -> Response[FamilyPlaningMethodologyNode]:
        try:
            register = await FamilyPlaningMethodologyBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Family Planing Methodology saved successful", data=register)
