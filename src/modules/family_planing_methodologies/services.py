from src.models import FamilyPlaningMethodologyModel
from src.modules import ModuleBase
from src.modules.family_planing_methodologies.input import FamilyPlaningMethodologyInput


class FamilyPlaningMethodologyService(ModuleBase[FamilyPlaningMethodologyModel, FamilyPlaningMethodologyInput, FamilyPlaningMethodologyInput]):
    pass


FamilyPlaningMethodologyBase = FamilyPlaningMethodologyService(FamilyPlaningMethodologyModel)
