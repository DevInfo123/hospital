from typing import Optional, List

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Lab Test Inventory Node")
class LabTestInventoryNode:
    guid: Optional[str] = None
    quantity: int
    inventory: InventoryNode
