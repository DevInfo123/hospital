from src.helpers.strawberry_input import StaffInput
from src.models import StaffModel
from src.modules import ModuleBase


class StaffService(ModuleBase[StaffModel, StaffInput, StaffInput]):
    pass


StaffBase = StaffService(StaffModel)
