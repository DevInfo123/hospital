import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.modules.workflows.inputs import WorkFlowInput
from src.modules.workflows.services import WorkflowBase
from src.modules.workflows.types import WorkFlowNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class WorkFlowQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_WORKFLOWS'])])
    def get_workflows(self, pagination: PaginationInput) -> Response[PaginationNode[WorkFlowNode]]:
        try:
            result = WorkflowBase.get_multi_paginated(pagination=pagination,
                                                      search_columns=['name', 'service'],
                                                      search_node=PaginationNode[WorkFlowNode],
                                                      fields_to_load=[])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_WORKFLOW'])])
    async def get_workflow(self, guid: str) -> Response[WorkFlowNode]:
        try:
            data = await WorkflowBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class WorkFlowMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_WORKFLOW'])])
    async def register_workflow(self, inputs: WorkFlowInput, info: Info) -> Response[None]:
        try:
            data = await WorkflowBase.save_records([inputs], info, {'name'})
            return Response(status=True, code=ResponseCode.SUCCESS, message="Workflow saved successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_WORKFLOW'])])
    async def delete_workflow(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await WorkflowBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await WorkflowBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None)
