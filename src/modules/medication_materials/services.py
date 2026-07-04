from src.models import MedicationMaterialModel
from src.modules import ModuleBase
from src.modules.medication_materials.inputs import MedicationMaterialInput


class MedicationMaterial(ModuleBase[MedicationMaterialModel, MedicationMaterialInput, MedicationMaterialInput]):
    pass


MedicationMaterialBase = MedicationMaterial(MedicationMaterialModel)
