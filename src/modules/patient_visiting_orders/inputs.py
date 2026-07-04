from typing import Optional, List

import strawberry


@strawberry.input()
class PatientVisitingOrderIn:
    guid: Optional[str] = None
    number: str
    name: str
    discount: Optional[float] = 0
    insurance_coverage: Optional[float] = 0
    patient_visiting_id: int
    amount: float
    file_to: str
    card_number: str

@strawberry.input()
class ConfirmPatientVisitingOrderIn:
    guid: str
    status: str
    order_guids: Optional[List[str]] = None


@strawberry.input()
class UpdatePatientVisitingOrderItemIn:
    guid: str
    quantity: int

@strawberry.input()
class PatientVisitingOrderUpdateStatusIn:
    guid: Optional[str] = None
    is_received: bool

@strawberry.input(description="Invoice Input")
class PatientVisitingOrderItemInput:
    guid: Optional[str] = None
    name: str
    order_id: int
    quantity: int
    price: float
    discount: Optional[float] = 0
    insurance_cover: Optional[float] = 0
    total_amount: float
    reference: str
