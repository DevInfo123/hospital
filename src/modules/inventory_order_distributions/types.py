from typing import Optional

import strawberry

from src.helpers.strawberry_types import MeasureUnitNode


@strawberry.type(description="Inventory Order Distribution Node")
class InventoryOrderDistributionNode:
    guid: str
    balance: int
