from src.models import ChildGrowthRateModel
from src.modules import ModuleBase
from src.modules.child_growth_rates.input import ChildGrowthRateInput


class ChildGrowthRateService(ModuleBase[ChildGrowthRateModel, ChildGrowthRateInput, ChildGrowthRateInput]):
    pass


ChildGrowthRateBase = ChildGrowthRateService(ChildGrowthRateModel)
