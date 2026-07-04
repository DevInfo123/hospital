import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.water_net.input import WaterNetInput
from src.modules.water_net.services import WaterNetBase
from src.modules.water_net.type import WaterNetNode
from src.setup.security import Info,  UserAuthExtension


@strawberry.type
class WaterNetQuery:
    @strawberry.field(extensions = [UserAuthExtension(['GET_WATERNETS'])])
    async def get_waternets(self, pagination: PaginationInput) -> Response[PaginationNode[WaterNetNode]]:
        try:
            data = await WaterNetBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[WaterNetNode],
                search_columns={'phone_number'}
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_WATERNET'])])
    async def get_waternet(self, guid: str) -> Response[WaterNetNode]:
        try:
            data = WaterNetBase.get(guid)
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
class WaterNetMutation:
    @strawberry.field()
    async def register_waternets(self, inputs: WaterNetInput, info: Info) -> Response[WaterNetNode]:
        try:
            if not inputs:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Please Provide Inputs",
                    data=None
                )
            register = await WaterNetBase.save_records([inputs], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message=f'{inputs.title} {inputs.full_name} Saved successful', data=register)
