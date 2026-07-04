from src.models import FamilyPlaningModel
from src.modules import ModuleBase
from src.modules.family_planing.input import FamilyPlaningInput


class FamilyPlaningService(ModuleBase[FamilyPlaningModel, FamilyPlaningInput, FamilyPlaningInput]):
    pass


FamilyPlaningBase = FamilyPlaningService(FamilyPlaningModel)
