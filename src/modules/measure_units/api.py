import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, MeasureUnitInput
from src.helpers.strawberry_types import PaginationNode, MeasureUnitNode
from src.modules.measure_units.services import MeasureUnitBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class MeasureUnitQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_measure_units(self, pagination: PaginationInput) -> Response[PaginationNode[MeasureUnitNode]]:
        try:
            data = await MeasureUnitBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[MeasureUnitNode],
                search_columns={'name', 'code'}
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Measure units Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_measure_unit(self, guid: str) -> Response[MeasureUnitNode]:
        try:
            data = MeasureUnitBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Measure units Retrieved Successfully",
            data=data
        )


@strawberry.type
class MeasureUnitMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_MEASURE_UNIT'])])
    async def register_measure_unit(self, inputs: MeasureUnitInput, info: Info) -> Response[MeasureUnitNode]:
        try:
            register = await MeasureUnitBase.save_records([inputs], info, {'name', 'code'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Measure Unit Saved successful", data=register)
