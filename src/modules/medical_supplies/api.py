import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.medical_supplies.inputs import MedicalSupplyInput
from src.modules.medical_supplies.services import MedicalSupplyBase
from src.modules.medical_supplies.types import MedicalSupplyNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class MedicalSupplyQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_MEDICAL_SUPPLIES'])])
    async def get_medical_supplies(self, pagination: PaginationInput) -> Response[PaginationNode[MedicalSupplyNode]]:
        try:
            data = await MedicalSupplyBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[MedicalSupplyNode],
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_MEDICAL_SUPPLY'])])
    async def get_medical_supply(self, guid: str) -> Response[MedicalSupplyNode]:
        try:
            data = MedicalSupplyBase.get(guid)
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
class MedicalSupplyMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_MEDICAL_SUPPLY'])])
    async def register_medical_supply(self, inputs: MedicalSupplyInput, info: Info) -> Response[MedicalSupplyNode]:
        try:
            register = await MedicalSupplyBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Medical Supply Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_MEDICAL_SUPPLY'])])
    async def delete_medical_supply(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await MedicalSupplyBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await MedicalSupplyBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Medical Supply Deleted Successfully",
            data=None)