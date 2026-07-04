from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Campus Store Inventories Node")
class InventoryAdjustmentNode:
    guid: str
    number: str
    created_at: str
    inventory: InventoryNode
    quantity: int
    balance: int
    remark: str
    status: Optional[str] = None
    request_from: str
    creator: Optional[CreatedBy] = None
