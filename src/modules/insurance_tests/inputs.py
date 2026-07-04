from typing import Optional, List

import strawberry


@strawberry.input()
class InsuranceTestListInput:
    guid: Optional[str] = None
    price: float
    code: str
    next_due_days: int
    lab_test_guid: str


@strawberry.input(description="Update Insurance Test Item Input")
class InsuranceTestItemInput:
    guid: str
    price: float
    code: str
    next_due_days: int


@strawberry.input(description="Insurance Test Input")
class InsuranceTestInput:
    guid: Optional[str] = None
    insurance_guid: str
    items: List[InsuranceTestListInput]


@strawberry.input()
class InsuranceTestListIn:
    guid: Optional[str] = None
    price: str
    lab_test_id: int
    next_due_days: int
    insurance_id: int
    code: str
