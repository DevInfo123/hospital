from typing import Optional

import strawberry


@strawberry.input(description="ChildGrowthRate Input")
class ChildGrowthRateInput:
    guid: Optional[str] = None
    name: str
    description: Optional[str] = None
