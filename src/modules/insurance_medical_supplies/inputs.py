from typing import Optional, List

import strawberry


@strawberry.input()
class InsuranceMedicalSupplyListInput:
    guid: Optional[str] = None
    price: float
    code: str
    next_due_days: int
    medical_supply_guid: str


@strawberry.input(description="Update Insurance Medical Supply Item Input")
class InsuranceMedicalSupplyItemInput:
    guid: str
    price: float
    code: str
    next_due_days: int


@strawberry.input(description="Insurance Medical Supply Input")
class InsuranceMedicalSupplyInput:
    guid: Optional[str] = None
    insurance_guid: str
    items: List[InsuranceMedicalSupplyListInput]


@strawberry.input()
class InsuranceMedicalSupplyListIn:
    guid: Optional[str] = None
    price: str
    medical_supply_id: int
    next_due_days: int
    insurance_id: int
    code: str
