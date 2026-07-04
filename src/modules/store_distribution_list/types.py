from typing import Optional

import strawberry
from src.modules.inventory_batch_list.types import InventoryBatchListNode


@strawberry.type(description="Store Distribution List Node")
class StoreDistributionListNode:
    guid: Optional[str] = None
    batch_list: InventoryBatchListNode
    quantity: int
    balance: int
    selling_price: float

    @strawberry.field
    def batch_number(self) -> Optional[str]:
        # Custom logic to get batch_number from batch_list or elsewhere
        return self.batch_number if hasattr(self, "batch_number") else None
