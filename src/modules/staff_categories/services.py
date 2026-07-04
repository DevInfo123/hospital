from src.helpers.strawberry_input import StaffCategoryInput
from src.models import StaffCategoryModel
from src.modules import ModuleBase


class StaffCategoryService(ModuleBase[StaffCategoryModel, StaffCategoryInput, StaffCategoryInput]):
    pass


StaffCategoryBase = StaffCategoryService(StaffCategoryModel)
