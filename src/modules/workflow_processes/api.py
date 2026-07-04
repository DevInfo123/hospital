import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.helpers.strawberry_types import CreatedBy
from src.modules.chain_of_approval_logs.services import WorkflowProcessLogBase
from src.modules.statuses.services import StatusBase
from src.modules.workflow_processes.inputs import WorkflowProcessInput, WorkflowProcessIn
from src.modules.workflow_processes.services import WorkflowProcessBase
from src.modules.workflow_processes.types import WorkflowProcessNode, ProcessStatusNode
from src.modules.workflows.services import WorkflowBase
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension


@strawberry.type
class WorkflowProcessQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_WORKFLOW_PROCESSES'])])
    async def get_workflow_processes(self, pagination: PaginationInput, workflow_guid: str) -> Response[
        PaginationNode[WorkflowProcessNode]]:
        try:
            work_flow = await WorkflowBase.get(workflow_guid)
            if work_flow:
                where_content = {
                    "workflow_id": work_flow.id,
                }
                result = WorkflowProcessBase.get_multi_paginated(pagination=pagination,
                                                                 search_columns=['previous_status', 'next_status'],
                                                                 search_node=PaginationNode[WorkflowProcessNode],
                                                                 fields_to_load=[],
                                                                 where_content=where_content)
            else:
                return Response(
                    status=False,
                    code=ResponseCode.NOT_FOUND,
                    message="Workflow Not Found",
                    data=None)
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_process_status(self, guid: str) -> Response[ProcessStatusNode]:
        try:
            data = None
            logs = await WorkflowProcessLogBase.is_exist({'process': guid}, False, sort_by=("id", "desc"))
            if not logs:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="No any history about this workflow process",
                    data=None)
            initial_log = logs[-1]

            # Formerly a get-created-by-key RabbitMQ RPC to muas; now a direct call.
            from src.modules.users.services import UserBase
            users_list = await UserBase.get_users_by_ids([initial_log.created_by])
            user = None
            if users_list:
                user = dict(users_list[0])
                del user['id']

            next_process = None
            current_process = ""
            if len(logs) > 1:
                to_status = logs[0].current_status
                current_process = StatusBase.is_exist({'name': to_status})
                next_process = await WorkflowProcessBase.is_exist({"workflow_id": initial_log.workflow_id,
                                                                   "previous_status": to_status}, False)
            else:
                log = logs[0]
                process = await WorkflowProcessBase.is_exist({"workflow_id": log.workflow_id, "is_initial": True})
                if process:
                    next_process = await WorkflowProcessBase.is_exist({"workflow_id": log.workflow_id,
                                                                       "previous_status": process.previous_status},
                                                                      False)
                    current_process = StatusBase.is_exist({'name': process.previous_status})
            logs = await WorkflowProcessLogBase.is_exist(query={'process': guid}, return_one=False,
                                                         sort_by=("id", "asc"), with_creator=True)
            if not logs:
                logs = None
            data = ProcessStatusNode(status=current_process, creator=CreatedBy(**user),
                                     next_processes=next_process, logs=logs)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_WORKFLOW_PROCESS'])])
    async def get_workflow_process(self, guid: str) -> Response[WorkflowProcessNode]:
        try:
            data = await WorkflowProcessBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class WorkflowProcessMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_WORKFLOW_PROCESS'])])
    async def register_workflow_process(self, inputs: WorkflowProcessInput, info: Info) -> Response[
        WorkflowProcessNode]:
        try:
            option = {"previous_status", "next_status"}
            c_input = inputs.__dict__
            work_flow = await WorkflowBase.get(c_input['workflow_guid'])
            if not work_flow:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Workflow does not exist",
                    data=None)

            c_input['workflow_id'] = work_flow.id
            del c_input['workflow_guid']

            if c_input['is_initial']:
                check_data = {
                    'workflow_id': c_input['workflow_id'],
                    'is_initial': c_input['is_initial'],
                }
                check_initial = await WorkflowProcessBase.is_exist(check_data)
                if check_initial:
                    if check_initial.guid != c_input['guid']:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Initial Process have already added to the workflow",
                            data=None)
            if c_input['is_final']:
                check_data = {
                    'workflow_id': c_input['workflow_id'],
                    'is_final': c_input['is_final'],
                }
                check_final = await WorkflowProcessBase.is_exist(check_data)
                if check_final:
                    if check_final.guid != c_input['guid']:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Final Process have already added to the workflow",
                            data=None)

                if c_input['allow_update'] or c_input['creator_can_forward']:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Final Process Can not be {'forwarded' if c_input['creator_can_forward'] else 'updated'}",
                        data=None)
            values = WorkflowProcessIn(**c_input)
            data = await WorkflowProcessBase.save_records([values], info, option, True)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Workflow Saved Successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_WORKFLOW_PROCESS'])])
    async def delete_workflow_process(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await WorkflowProcessBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await WorkflowProcessBase.delete(data, info)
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
