from src.models.area_of_residences import AreaOfResidenceModel
from src.modules import ModuleBase
from src.modules.area_of_residences.input import AreaOfResidenceInput


class AreaOfResidenceService(ModuleBase[AreaOfResidenceModel, AreaOfResidenceInput, AreaOfResidenceInput]):
    pass


AreaOfResidenceBase = AreaOfResidenceService(AreaOfResidenceModel)
