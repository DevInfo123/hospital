from src.models import ChildGrowthModel
from src.modules import ModuleBase
from src.modules.child_growths.input import ChildGrowthInput


class ChildGrowthService(ModuleBase[ChildGrowthModel, ChildGrowthInput, ChildGrowthInput]):
    pass


ChildGrowthBase = ChildGrowthService(ChildGrowthModel)
