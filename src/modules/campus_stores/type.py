from typing import Optional

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Campus Store Inventories Node")
class CampusStoreInventoryNode:
    guid: str
    inventory: InventoryNode
    balance: int
    campus_guid: str
