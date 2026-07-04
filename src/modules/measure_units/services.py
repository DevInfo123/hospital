from src.helpers.strawberry_input import MeasureUnitInput
from src.models.measure_units import MeasureUnitModel
from src.modules import ModuleBase


class MeasureUnitService(ModuleBase[MeasureUnitModel, MeasureUnitInput, MeasureUnitInput]):
    pass


MeasureUnitBase = MeasureUnitService(MeasureUnitModel)
