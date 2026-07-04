from src.models import InventoryModel
from src.modules import ModuleBase
from src.modules.inventories.inputs import InventoryInput


class InventoryService(ModuleBase[InventoryModel, InventoryInput, InventoryInput]):
    pass


InventoryBase = InventoryService(InventoryModel)
