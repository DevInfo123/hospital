import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.modules.referral_types.input import ReferralTypeInput
from src.modules.referral_types.services import ReferralTypeBase
from src.modules.referral_types.type import ReferralTypeNode
from src.setup.security import Info, UserAuthExtension
from src.helpers.strawberry_types import PaginationNode


@strawberry.type
class ReferralTypeQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_REFERRAL_TYPES'])])
    async def get_referral_types(self, pagination: PaginationInput) -> Response[PaginationNode[ReferralTypeNode]]:
        try:
            data = await ReferralTypeBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[ReferralTypeNode],
                search_columns={'name', 'code'}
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_REFERRAL_TYPE'])])
    async def get_referral_type(self, guid: str) -> Response[ReferralTypeNode]:
        try:
            data = ReferralTypeBase.get(guid)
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
class ReferralTypeMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_REFERRAL_TYPE'])])
    async def register_referral_type(self, inputs: ReferralTypeInput, info: Info) -> Response[ReferralTypeNode]:
        try:
            register = await ReferralTypeBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Referral saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_REFERRAL_TYPE'])])
    async def delete_referral_type(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await ReferralTypeBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await ReferralTypeBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Referral Type Deleted Successfully",
            data=None)
