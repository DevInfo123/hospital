import strawberry
from src.helpers.response import ResponseData, ResponseCode, OtherResponse
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode, UserNode
from src.modules.lock_account.services import LockStaffBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class LockStaffAccountQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_LOCKED_STAFF_ACCOUNTS'])])
    async def get_lock_staff_accounts(self, pagination: PaginationInput) -> ResponseData[PaginationNode[UserNode]]:
        try:
            search_columns = ['first_name', 'last_name', 'email', 'phone_number']
            data = await LockStaffBase.get_multi_paginated_for_deleted(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[UserNode],
                relationships_to_join=[],
                fields_to_load=[],
            )
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_LOCKED_STAFF_ACCOUNT'])])
    async def get_lock_staff_account(self, guid: str) -> ResponseData[UserNode]:
        try:
            data = await LockStaffBase.get_for_deleted(guid)
            if not data:
                return ResponseData(data)
        except Exception as e:
            print(e)
            data = None
        return ResponseData(data)


@strawberry.type
class LockStaffAccountMutation:

    @strawberry.field(extensions=[UserAuthExtension(['LOCK_STAFF_ACCOUNT'])])
    async def lock_staff_account(self, guid: str, info: Info) -> OtherResponse:
        try:
            data = await LockStaffBase.get(guid)
            if not data:
                return OtherResponse(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Staff Not Found")
            await LockStaffBase.lock_user_account(data, info)
        except Exception as e:
            return OtherResponse(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e))

        return OtherResponse(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Staff Locked Successfully")

    @strawberry.field(extensions=[UserAuthExtension(['RESTORE_LOCKED_STAFF_ACCOUNT'])])
    async def restore_locked_staff_account(self, guid: str, info: Info) -> OtherResponse:
        try:
            data = await LockStaffBase.get_for_deleted(guid)
            if not data:
                return OtherResponse(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Staff Not Found")
            await LockStaffBase.restore_deleted(data, info)
        except Exception as e:
            return OtherResponse(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e))

        return OtherResponse(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Staff Restoration Successfully")
