import strawberry

from src.modules.institutions.input import InstitutionInput
from src.modules.institutions.services import InstitutionBase
from src.modules.institutions.type import InstitutionNode
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.setup.security import Info,  UserAuthExtension


@strawberry.type
class InstitutionQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INSTITUTIONS'])])
    async def get_institutions(self, pagination: PaginationInput) -> Response[PaginationNode[InstitutionNode]]:
        try:
            data = await InstitutionBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InstitutionNode],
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INSTITUTION'])])
    async def get_institution(self, guid: str) -> Response[InstitutionNode]:
        try:
            data = InstitutionBase.get(guid)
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
class InstitutionMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INSTITUTION'])])
    async def register_institution(self, inputs: InstitutionInput, info: Info) -> Response[InstitutionNode]:
        try:
            register = await InstitutionBase.save_records([inputs], info, {'name','code','address','phone','email'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Institution Saved successful", data=register)
