from src.helpers.strawberry_input import UserInput
from src.modules import ModuleBase
from src.models import UserModel


class LockStaffService(ModuleBase[UserModel, UserInput, UserInput]):
    pass


LockStaffBase = LockStaffService(UserModel)
