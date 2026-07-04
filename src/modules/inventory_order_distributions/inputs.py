from typing import Optional

import strawberry


@strawberry.input(description="Inventory Order Distribution Input")
class InventoryOrderDistributionInput:
    guid: Optional[str] = None
    order_item_id: int
    distribution_item_id: int
    balance: int
