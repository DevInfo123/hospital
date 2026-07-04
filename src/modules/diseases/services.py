from src.models import DiseaseModel
from src.modules import ModuleBase
from src.modules.diseases.input import DiseaseInput


class DiseaseService(ModuleBase[DiseaseModel, DiseaseInput, DiseaseInput]):
    pass


DiseaseBase = DiseaseService(DiseaseModel)
