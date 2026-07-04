from src.models import DosageModel, WaterNetModel
from src.modules import ModuleBase
from src.modules.water_net.input import WaterNetInput


class WaterNetService(ModuleBase[WaterNetModel, WaterNetInput, WaterNetInput]):
    pass


WaterNetBase = WaterNetService(WaterNetModel)
