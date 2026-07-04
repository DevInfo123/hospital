from src.models.diseases_category import DiseaseCategoryModel
from src.modules import ModuleBase
from src.modules.diseases_categories.input import DiseaseCategoryInput


class DiseaseCategoryService(ModuleBase[DiseaseCategoryModel, DiseaseCategoryInput, DiseaseCategoryInput]):
    pass


DiseaseCategoryBase = DiseaseCategoryService(DiseaseCategoryModel)
