from typing import Optional

import strawberry


@strawberry.type(description="Child Growth Rate Node")
class ChildGrowthRateNode:
    guid: str
    name: str
    description: Optional[str] = None
