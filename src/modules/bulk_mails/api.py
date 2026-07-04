import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.bulk_mails.input import BulkMailInput
from src.modules.bulk_mails.services import BulkMailBase
from src.modules.bulk_mails.type import BulkMailNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class BulkMailQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_BULK_MAILS'])])
    async def get_bulk_mails(self, pagination: PaginationInput) -> Response[PaginationNode[BulkMailNode]]:
        try:
            data = await BulkMailBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[BulkMailNode],
                search_columns={'name', 'code', 'mails'},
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_BULK_MAIL'])])
    async def get_bulk_mail(self, guid: str) -> Response[BulkMailNode]:
        try:
            data = BulkMailBase.get(guid)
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
class BulkMailMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_BULK_MAIL'])])
    async def register_bulk_mail(self, inputs: BulkMailInput, info: Info) -> Response[BulkMailNode]:
        try:
            inputs.code = inputs.name.replace(" ", "_").upper()
            inputs.mails = inputs.mails.replace(" ", "")
            register = await BulkMailBase.save_records([inputs], info, {'code'})
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Bulk Mail Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_BULK_MAIL'])])
    async def delete_bulk_mail(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await BulkMailBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await BulkMailBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="BulkMail Deleted Successfully",
            data=None)
