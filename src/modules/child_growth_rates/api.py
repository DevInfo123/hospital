import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.modules.child_growth_rates.input import ChildGrowthRateInput
from src.modules.child_growth_rates.services import ChildGrowthRateBase
from src.modules.child_growth_rates.type import ChildGrowthRateNode
from src.setup.security import Info, UserAuthExtension
from src.helpers.strawberry_types import PaginationNode


@strawberry.type
class ChildGrowthRateQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_CHILD_GROWTH_RATES'])])
    async def get_child_growth_rates(self, pagination: PaginationInput) -> Response[PaginationNode[ChildGrowthRateNode]]:
        try:
            data = await ChildGrowthRateBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[ChildGrowthRateNode],
                search_columns={'name'}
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_CHILD_GROWTH_RATE'])])
    async def get_child_growth_rate(self, guid: str) -> Response[ChildGrowthRateNode]:
        try:
            data = ChildGrowthRateBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Referral Retrieved Successfully",
            data=data
        )


@strawberry.type
class ChildGrowthRateMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_CHILD_GROWTH_RATE'])])
    async def register_child_growth_rate(self, inputs: ChildGrowthRateInput, info: Info) -> Response[ChildGrowthRateNode]:
        try:
            register = await ChildGrowthRateBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Referral saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_CHILD_GROWTH_RATE'])])
    async def delete_child_growth_rate(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await ChildGrowthRateBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await ChildGrowthRateBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Child Growth Rate Deleted Successfully",
            data=None)
