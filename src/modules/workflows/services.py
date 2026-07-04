from typing import Dict

from src.helpers.strawberry_input import WorkflowsInput
from src.models import WorkflowsModel
from src.modules import ModuleBase
from src.modules.chain_of_approval_logs.inputs import WorkflowProcessLogInput
from src.modules.chain_of_approval_logs.services import WorkflowProcessLogBase
from src.modules.workflow_processes.services import WorkflowProcessBase


class WorkflowService(ModuleBase[WorkflowsModel, WorkflowsInput, WorkflowsInput]):
    @staticmethod
    async def validate_chain_of_approval_request(data: Dict) -> Dict:
        """
        Validate a proposed chain-of-approval status transition and return
        the result directly.

        This used to be the RPC side of the `chain-of-approval-key` RabbitMQ
        exchange: mhcs would publish a request and block (up to 10s) waiting
        for macs to reply over a temporary queue. Now mhcs calls this
        directly - see src.modules.__init__.ModuleBase.save_records in the
        hospital-ops domain.
        """
        work_flow = await WorkflowBase.is_exist({"name": data['name']})
        if work_flow:
            if data['action'] == 'UPDATE':
                response = await WorkflowBase.validate_workflow_process(work_flow, data)
            elif data['action'] == 'INITIAL':
                response = await WorkflowBase.get_workflow_initial_status(work_flow, data)
            else:
                response = {
                    "status": False,
                    "message": f"Unknown {data['action']} action",
                    "data": None
                }
        else:
            response = {
                "status": False,
                "message": f"Workflow {data['name']} does not exist",
                "data": None
            }
        return response

    @staticmethod
    async def get_workflow_initial_status(work_flow, data):
        initial_process = await WorkflowProcessBase.is_exist({"workflow_id": work_flow.id, "is_initial": True})
        if initial_process:
            return {
                "status": True,
                "message": f"{initial_process.previous_status} is Initial Status for {data['action']} workflow",
                "data": initial_process.previous_status
            }
        return {
            "status": False,
            "message": f"Initial Status for {data['action']} workflow is not initialized",
            "data": None
        }

    @staticmethod
    async def validate_workflow_process(work_flow, data):
        process, logs = await WorkflowBase.get_process_current_workflow_process(work_flow, data)
        if not process:
            return {
                "status": False,
                "message": "There is no any next process from the current one for this activity",
                "data": None
            }
        creator = logs[0]
        last_log = logs[-1]
        if data['previous_status'] == data['new_status']:
            if data['other_field_changed']:
                if not process.allow_update:
                    return {
                        "status": False,
                        "message": "No any updated allowed for this stage",
                        "data": None
                    }
                elif process.creator_can_forward:
                    if creator.created_by != data['user']:
                        return {
                            "status": False,
                            "message": "Only creator can update",
                            "data": None
                        }
                else:
                    if creator.created_by == data['user']:
                        return {
                            "status": False,
                            "message": "You can not update any thing at this stage",
                            "data": None
                        }
            elif process.creator_can_forward:
                if creator.created_by != data['user']:
                    return {
                        "status": False,
                        "message": "Only creator can update",
                        "data": None
                    }
            else:
                return {
                    "status": False,
                    "message": f"Workflow principle does not allow shifting status to the same status eg."
                               f" {data['previous_status']} to {data['new_status']}",
                    "data": None
                }
        else:
            if last_log.current_status != data['previous_status']:
                return {
                    "status": False,
                    "message": f"Last recorded status is {last_log.current_status}, but  {data['previous_status']}  "
                               f"provided that is not recognized",
                    "data": None
                }
            if data['other_field_changed']:
                if not process.allow_update:
                    return {
                        "status": False,
                        "message": "No any updated allowed for this stage",
                        "data": None
                    }
                elif process.creator_can_forward:
                    if creator.created_by != data['user']:
                        return {
                            "status": False,
                            "message": "Only creator can forward",
                            "data": None
                        }
                else:
                    if creator.created_by == data['user']:
                        return {
                            "status": False,
                            "message": "You can not forward what you have created at this stage",
                            "data": None
                        }
                    elif last_log.created_by == data['user']:
                        return {
                            "status": False,
                            "message": f"You are the one forwarded to current stage {last_log.current_status}, "
                                       f"now you can not can not forward again to next stage",
                            "data": None
                        }
            elif process.creator_can_forward:
                if creator.created_by != data['user']:
                    return {
                        "status": False,
                        "message": "Only creator can update",
                        "data": None
                    }
            else:
                if creator.created_by == data['user']:
                    return {
                        "status": False,
                        "message": "You can not forward what you have created at this stage",
                        "data": None
                    }
                elif last_log.created_by == data['user']:
                    return {
                        "status": False,
                        "message": f"You are the one forwarded to current stage {last_log.current_status}, "
                                   f"now you can not can not forward again to next stage",
                        "data": None
                    }

        return {
            "status": True,
            "message": "Workflow process policy verified",
            "data": None
        }

    @staticmethod
    async def get_process_current_workflow_process(work_flow, data):
        check = {
            'workflow_id': work_flow.id,
            'process': data['guid']
        }
        logs = await WorkflowProcessLogBase.is_exist(check, False, sort_by=("id", "asc"))
        if not logs:
            return None
        if len(logs) > 1:
            status_new = data['new_status']
            status_pre = data['previous_status']
            if data['previous_status'] == data['new_status']:
                process = await WorkflowProcessBase.is_exist(
                    {"workflow_id": work_flow.id, "is_initial": True, 'previous_status': status_pre})
                if not process:
                    process = await WorkflowProcessBase.is_exist(
                        {"workflow_id": work_flow.id, "is_initial": True, 'previous_status': status_pre})
            else:
                process = await WorkflowProcessBase.is_exist(
                    {"workflow_id": work_flow.id, "previous_status": status_pre,
                     "next_status": status_new})
        else:
            process = await WorkflowProcessBase.is_exist({"workflow_id": work_flow.id, "is_initial": True})

        return process, logs

    @staticmethod
    async def commit_chain_of_approval(data: Dict) -> None:
        """
        Record a chain-of-approval status transition in the audit log.

        Formerly the fire-and-forget side of `chain-of-approval-key`
        (mhcs -> macs). Now a direct call from mhcs's save path.
        """
        work_flow = await WorkflowBase.is_exist({"name": data['name']})
        in_data = {
            'workflow_id': work_flow.id,
            'process': data['guid'],
            'current_status': data['status'],
            'created_by': data['user'],
            'reason': data.get('reason', None),
        }
        await WorkflowProcessLogBase.save_records([WorkflowProcessLogInput(**in_data)])


WorkflowBase = WorkflowService(WorkflowsModel)
