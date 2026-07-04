from src.models.inventory_orders import InventoryOrderModel
from src.modules import ModuleBase
from src.modules.inventory_orders.inputs import InventoryOrderInput


class InventoryOrderService(ModuleBase[InventoryOrderModel, InventoryOrderInput, InventoryOrderInput]):
    pass


InventoryOrderBase = InventoryOrderService(InventoryOrderModel)
