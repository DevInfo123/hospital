from typing import Optional, List

import strawberry


@strawberry.input()
class InsuranceMedicineListInput:
    guid: Optional[str] = None
    price: float
    code: str
    next_due_days: int
    max_quantity: int
    inventory_guid: str


@strawberry.input(description="Insurance Medicine Input")
class InsuranceMedicineInput:
    guid: Optional[str] = None
    insurance_guid: str
    items: List[InsuranceMedicineListInput]


@strawberry.input(description="Update Insurance Medicine Item Input")
class InsuranceMedicineItemInput:
    guid: str
    price: float
    code: str
    next_due_days: int
    max_quantity: int


@strawberry.input()
class InsuranceMedicineListIn:
    guid: Optional[str] = None
    price: float
    inventory_id: int
    insurance_id: int
    next_due_days: int
    code: str
    max_quantity: int
