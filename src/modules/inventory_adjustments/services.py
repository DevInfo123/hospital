from src.models.inventory_adjustments import InventoryAdjustmentModel
from src.modules import ModuleBase
from src.modules.inventory_adjustments.input import InventoryAdjustmentInput


class InventoryAdjustmentService(ModuleBase[InventoryAdjustmentModel, InventoryAdjustmentInput, InventoryAdjustmentInput]):
    pass


InventoryAdjustmentBase = InventoryAdjustmentService(InventoryAdjustmentModel)
