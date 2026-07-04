from typing import Optional

import strawberry

from src.models import InventoryBatchModel
from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Inventory Batch List Node")
class InventoryBatchListNode:
    guid: Optional[str] = None
    inventory: InventoryNode
    expire_date: Optional[str] = None
    quantity: int
    balance: int
    buying_price: float
    selling_price: float


@strawberry.type(description="Inventory For Distribution List Node")
class InventoryForDistributionListNode:
    guid: str
    name: str
    balance: int
    batch_number: str
    selling_price: float
