from typing import Optional, List

import strawberry

from src.modules.invoice_items.type import InvoiceItemsNode
from src.modules.patient_visitings.type import PatientVisitingNode


@strawberry.type(description="Invoice Node")
class InvoiceNode:
    guid: str
    number: str
    discount: float
    insurance_coverage: float
    visiting: PatientVisitingNode
    invoice_items: List[InvoiceItemsNode]
    amount: float
    # file_to: str
    is_full_paid: bool
    amount_paid: float
    created_at: str
