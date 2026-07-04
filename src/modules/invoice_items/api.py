import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.insurances.input import InsuranceInput
from src.modules.insurances.services import InsuranceBase
from src.modules.insurances.type import InsuranceNode
from src.setup.security import Info,  UserAuthExtension


@strawberry.type
class InvoiceItemQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCES'])])
    async def get_insurances(self, pagination: PaginationInput) -> Response[PaginationNode[InsuranceNode]]:
        try:
            data = await InsuranceBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InsuranceNode],
                search_columns={'name', 'code'}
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE'])])
    async def get_insurance(self, guid: str) -> Response[InsuranceNode]:
        try:
            data = InsuranceBase.get(guid)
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
class InvoiceItemMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INSURANCE'])])
    async def register_insurance(self, inputs: InsuranceInput, info: Info) -> Response[InsuranceNode]:
        try:
            register = await InsuranceBase.save_records([inputs], info, {'name', 'code'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Insurance Saved successful", data=register)
