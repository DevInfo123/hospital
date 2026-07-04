from src.models import WorkflowProcessLogModel
from src.modules import ModuleBase
from src.modules.chain_of_approval_logs.inputs import WorkflowProcessLogInput


class WorkflowProcessLogService(ModuleBase[WorkflowProcessLogModel, WorkflowProcessLogInput, WorkflowProcessLogInput]):
    pass


WorkflowProcessLogBase = WorkflowProcessLogService(WorkflowProcessLogModel)
