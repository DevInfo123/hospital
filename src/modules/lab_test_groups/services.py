from src.models import LabTestGroupModel
from src.modules import ModuleBase
from src.modules.lab_test_groups.input import LabTestGroupInput


class LabTestGroupService(ModuleBase[LabTestGroupModel, LabTestGroupInput, LabTestGroupInput]):
    pass


LabTestGroupBase = LabTestGroupService(LabTestGroupModel)
