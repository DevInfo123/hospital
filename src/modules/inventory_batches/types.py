from typing import Optional, List

import strawberry

from src.modules.inventory_batch_list.types import InventoryBatchListNode


@strawberry.type(description="Inventory Batch Node")
class InventoryBatchNode:
    guid: Optional[str] = None
    batch_number: str
    received_date: str
    status: str
    provider: Optional[str] = None
    batch_items: List[InventoryBatchListNode]
