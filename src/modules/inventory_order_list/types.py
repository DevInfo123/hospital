from typing import Optional

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Store Distribution List Node")
class InventoryOrderListNode:
    guid: Optional[str] = None
    inventory: InventoryNode
    quantity: int
    full_allocated: bool
    quantity_provided: int
