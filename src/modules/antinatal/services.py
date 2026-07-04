from src.models import AntinatalModel
from src.modules import ModuleBase
from src.modules.antinatal.input import AntinatalInput


class AntinatalService(ModuleBase[AntinatalModel, AntinatalInput, AntinatalInput]):
    pass


AntinatalBase = AntinatalService(AntinatalModel)
