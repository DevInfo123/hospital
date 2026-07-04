import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, MaritalStatusInput
from src.helpers.strawberry_types import PaginationNode, MaritalStatusNode
from src.modules.marital_statuses.services import MaritalStatusBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class MaritalStatusQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_marital_statuses(self, pagination: PaginationInput) -> Response[PaginationNode[MaritalStatusNode]]:
        try:
            data = await MaritalStatusBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[MaritalStatusNode],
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

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_marital_status(self, guid: str) -> Response[MaritalStatusNode]:
        try:
            data = MaritalStatusBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Marital Status Retrieved Successfully",
            data=data
        )


@strawberry.type
class MaritalStatusMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_MARITAL_STATUS'])])
    async def register_marital_status(self, inputs: MaritalStatusInput, info: Info) -> Response[MaritalStatusNode]:
        try:
            register = await MaritalStatusBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Marital Status saved successful",
                        data=register)
