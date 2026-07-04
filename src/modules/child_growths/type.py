from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.child_growth_rates.type import ChildGrowthRateNode


@strawberry.type(description="ChildGrowth Node")
class ChildGrowthNode:
    guid: str
    created_at: str
    weight: float
    height: float
    rate: Optional[ChildGrowthRateNode] = None
    creator: Optional[CreatedBy] = None
