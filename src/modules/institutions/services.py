from src.models.institutions import InstitutionModel
from src.modules.institutions.input import InstitutionInput
from src.modules import ModuleBase



class InstitutionService(ModuleBase[InstitutionModel, InstitutionInput, InstitutionInput]):
    pass


InstitutionBase = InstitutionService(InstitutionModel)
