from typing import Optional

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Dispensing Zone Inventories Node")
class DispensingZoneStockInventoryNode:
    guid: str
    inventory: InventoryNode
    balance: int
    min_balance: int


@strawberry.type()
class DispensingZoneStockSummaryNode:
    guid: str
    name: str
    dispensed: int
    received: int
    adjusted: int
    balance: int
    transferred: Optional[int] = 0
