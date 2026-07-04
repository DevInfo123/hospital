from typing import Optional, List

import strawberry

from src.modules.patient_visitings.type import PatientVisitingNode



@strawberry.type(description="Invoice Item Node")
class PatientVisitingOrderItemsNode:
    guid: str
    name: str
    quantity: int
    discount: float
    reference: str
    price: float
    total_amount: float
    available_stock: Optional[int] = 0


@strawberry.type(description="Patient File Movement Node")
class PatientVisitingOrderNode:
    guid: str
    created_at: str
    number: str
    discount: float
    insurance_coverage: float
    visiting: PatientVisitingNode
    order_items: List[PatientVisitingOrderItemsNode]
    amount: float
    file_to: str
