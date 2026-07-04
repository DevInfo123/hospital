from src.helpers.strawberry_input import StatusInput
from src.models import ApprovalStatusModel
from src.modules import ModuleBase


class StatusService(ModuleBase[ApprovalStatusModel, StatusInput, StatusInput]):
    pass


StatusBase = StatusService(ApprovalStatusModel)
