from src.models import OccupationModel
from src.modules import ModuleBase
from src.modules.occupations.input import OccupationInput


class OccupationService(ModuleBase[OccupationModel, OccupationInput, OccupationInput]):
    pass


OccupationBase = OccupationService(OccupationModel)
