from typing import Optional

import strawberry


@strawberry.input(description="Lab Test Input")
class LabTestInput:
    guid: Optional[str] = None
    group_guid: str
    name: str
    is_blood_test: Optional[bool] = False
    require_high_blood: Optional[bool] = False
    rch_usage: Optional[bool] = False
    description: str
    price: float


@strawberry.input(description="Lab Test Input")
class LabTestIn:
    guid: Optional[str] = None
    group_id: int
    name: str
    description: str
    price: float
    rch_usage: bool
    campus_guid: Optional[str] = None
    is_blood_test: Optional[bool] = False
    require_high_blood: Optional[bool] = False
