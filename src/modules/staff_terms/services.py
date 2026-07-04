from src.helpers.strawberry_input import StaffTermInput
from src.models import StaffTermModel
from src.modules import ModuleBase


class StaffTermService(ModuleBase[StaffTermModel, StaffTermInput, StaffTermInput]):
    pass


StaffTermBase = StaffTermService(StaffTermModel)
