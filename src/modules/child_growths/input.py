from typing import Optional

import strawberry


@strawberry.input(description="Child Growth Input")
class ChildGrowthInput:
    guid: Optional[str] = None
    weight: float
    height: Optional[float] = 0
    rate_guid: str
    patient_guid: str

@strawberry.input(description="Child Growth Input")
class ChildGrowthIn:
    guid: Optional[str] = None
    weight: float
    height: float
    rate_id: int
    patient_id: int