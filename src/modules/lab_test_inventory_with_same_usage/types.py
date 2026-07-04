from typing import Optional, List

import strawberry

from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Lab Test Inventory With Same Usage Input")
class LabTestInventoryWithSameUsageNode:
    guid: str
    priority_inventory: InventoryNode
    same_inventory: InventoryNode

