from src.helpers.strawberry_input import CampusInput
from src.models import CampusModel
from src.modules import ModuleBase


class CampusService(ModuleBase[CampusModel, CampusInput, CampusInput]):
    pass


CampusBase = CampusService(CampusModel)
