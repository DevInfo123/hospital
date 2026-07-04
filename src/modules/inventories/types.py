from typing import Optional

import strawberry

from src.helpers.strawberry_types import MeasureUnitNode


@strawberry.type(description="Inventory Node")
class InventoryNode:
    guid: str
    name: str
    is_expired: bool
    is_reusable: bool
    type: str
    min_quantity: int
    balance: Optional[int] = 0
    price: Optional[float] = 0
    measure_unit: MeasureUnitNode
    require_material: bool
    description: Optional[str] = None
    used_once: Optional[bool] = False
