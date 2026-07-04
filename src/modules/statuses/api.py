import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import StatusInput, PaginationInput, PaginationNode
from src.helpers.strawberry_types import StatusNode
from src.modules.statuses.services import StatusBase
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension


@strawberry.type
class StatusQuery:
    @strawberry.field()
    def get_approval_statuses(self, pagination: PaginationInput) -> Response[PaginationNode[StatusNode]]:
        try:
            result = StatusBase.get_multi_paginated(pagination=pagination,
                                                    search_columns=['name'],
                                                    search_node=PaginationNode[StatusNode],
                                                    fields_to_load=[])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Approval Status Retrieved Successfully",
            data=result)

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_approval_status(self, guid: str) -> Response[StatusNode]:
        try:
            data = await StatusBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Approval Status Retrieved Successfully",
            data=data)


@strawberry.type
class StatusMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_APPROVE_STATUS'])])
    async def register_approval_status(self, inputs: StatusInput, info: Info) -> Response[StatusNode]:
        try:
            option = {"name"}
            data = await StatusBase.save_records([inputs], info, option)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Approval Status Saved Successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)
