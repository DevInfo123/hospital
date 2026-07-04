from typing import Optional, List

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Insurance Medicine Node")
class InsuranceMedicineNode:
    guid: Optional[str] = None
    price: float
    inventory: InventoryNode
    code: str
    next_due_days: Optional[int] = None
    max_quantity: Optional[int] = None
