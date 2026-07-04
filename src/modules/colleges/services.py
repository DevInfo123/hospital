from src.helpers.strawberry_input import CollegeInput
from src.models import CollegeModel
from src.modules import ModuleBase


class CollegeService(ModuleBase[CollegeModel, CollegeInput, CollegeInput]):
    pass


CollegeBase = CollegeService(CollegeModel)
