import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.dosages.input import DosageInput
from src.modules.dosages.services import DosageBase
from src.modules.dosages.type import DosageNode
from src.setup.security import Info,  UserAuthExtension


@strawberry.type
class DosageQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_DOSAGES'])])
    async def get_dosages(self, pagination: PaginationInput) -> Response[PaginationNode[DosageNode]]:
        try:
            data = await DosageBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[DosageNode],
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_DOSAGE'])])
    async def get_dosage(self, guid: str) -> Response[DosageNode]:
        try:
            data = DosageBase.get(guid)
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
class DosageMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_DOSAGE'])])
    async def register_dosage(self, inputs: DosageInput, info: Info) -> Response[DosageNode]:
        try:
            if inputs.quantity < 1:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Please Provide Dosage Quantity",
                    data=None
                )
            register = await DosageBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Dosage Saved successful", data=register)
