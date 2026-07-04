from src.models.medical_supplies import MedicalSupplyModel
from src.modules import ModuleBase
from src.modules.medical_supplies.inputs import MedicalSupplyInput


class MedicalSupplyService(ModuleBase[MedicalSupplyModel, MedicalSupplyInput, MedicalSupplyInput]):
    pass


MedicalSupplyBase = MedicalSupplyService(MedicalSupplyModel)
