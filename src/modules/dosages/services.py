from src.models import DosageModel
from src.modules import ModuleBase
from src.modules.dosages.input import DosageInput


class DosageService(ModuleBase[DosageModel, DosageInput, DosageInput]):
    pass


DosageBase = DosageService(DosageModel)
