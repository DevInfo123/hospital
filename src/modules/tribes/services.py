from src.models import TribeModel
from src.modules import ModuleBase
from src.modules.tribes.input import TribeInput


class TribeService(ModuleBase[TribeModel, TribeInput, TribeInput]):
    pass


TribeBase = TribeService(TribeModel)
