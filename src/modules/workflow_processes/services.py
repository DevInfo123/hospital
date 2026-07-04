from src.helpers.strawberry_input import WorkflowsInput
from src.models import WorkflowProcessModel
from src.modules import ModuleBase


class WorkflowProcessService(ModuleBase[WorkflowProcessModel, WorkflowsInput, WorkflowsInput]):
    pass


WorkflowProcessBase = WorkflowProcessService(WorkflowProcessModel)
