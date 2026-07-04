import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, SalutationInput
from src.helpers.strawberry_types import PaginationNode, SalutationNode
from src.modules.salutations.services import SalutationBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class SalutationQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_salutations(self, pagination: PaginationInput) -> Response[PaginationNode[SalutationNode]]:
        try:
            data = await SalutationBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[SalutationNode],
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
    async def get_salutation(self, guid: str) -> Response[SalutationNode]:
        try:
            data = SalutationBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Salutation Retrieved Successfully",
            data=data
        )


@strawberry.type
class SalutationMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_SALUTATION'])])
    async def register_salutation(self, inputs: SalutationInput, info: Info) -> Response[SalutationNode]:
        try:
            register = await SalutationBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Salutation saved successful",
                        data=register)
