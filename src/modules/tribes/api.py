import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.tribes.input import TribeInput
from src.modules.tribes.services import TribeBase
from src.modules.tribes.type import TribeNode
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension


@strawberry.type
class TribeQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_tribes(self, pagination: PaginationInput) -> Response[PaginationNode[TribeNode]]:
        try:
            data = await TribeBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[TribeNode],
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
    async def get_tribe(self, guid: str) -> Response[TribeNode]:
        try:
            data = TribeBase.get(guid)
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
class TribeMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_TRIBE'])])
    async def register_tribe(self, inputs: TribeInput, info: Info) -> Response[TribeNode]:
        try:
            register = await TribeBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Tribe Saved successful", data=register)
