from typing import Optional

import strawberry


@strawberry.input(description="Invoice Input")
class InvoiceInput:
    guid: Optional[str] = None
    number: str
    name: str
    discount: Optional[float] = 0
    insurance_coverage: Optional[float] = 0
    patient_visiting_id: int
    amount_paid: Optional[float] = 0
    amount: float
    file_to: str
