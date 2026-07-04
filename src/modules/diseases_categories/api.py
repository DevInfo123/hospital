import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.diseases_categories.input import DiseaseCategoryInput
from src.modules.diseases_categories.services import DiseaseCategoryBase
from src.modules.diseases_categories.type import DiseaseCategoryNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class DiseaseCategoryQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_DISEASE_CATEGORIES'])])
    async def get_disease_categories(self, pagination: PaginationInput) -> Response[PaginationNode[DiseaseCategoryNode]]:
        try:
            data = await DiseaseCategoryBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[DiseaseCategoryNode],
                search_columns={'name'}
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_DISEASE_CATEGORY'])])
    async def get_disease_category(self, guid: str) -> Response[DiseaseCategoryNode]:
        try:
            data = DiseaseCategoryBase.get(guid)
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
class DiseaseCategoryMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_DISEASE_CATEGORY'])])
    async def register_disease_category(self, inputs: DiseaseCategoryInput, info: Info) -> Response[DiseaseCategoryNode]:
        try:
            register = await DiseaseCategoryBase.save_records([inputs], info, {'name'})
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Disease Category Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_DISEASE_CATEGORY'])])
    async def delete_disease_category(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await DiseaseCategoryBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await DiseaseCategoryBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Disease Category Deleted Successfully",
            data=None)
