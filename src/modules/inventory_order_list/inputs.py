from typing import Optional

import strawberry


@strawberry.input(description="Inventory Order List Input")
class InventoryOrderListInput:
    guid: Optional[str] = None
    inventory_guid: str
    quantity: int


@strawberry.input(description="Inventory Order List Input")
class InventoryOrderListIn:
    guid: Optional[str] = None
    inventory_id: int
    inventory_order_id: int
    quantity: int
    quantity_provided: Optional[int] = 0
    full_allocated: Optional[bool] = False


