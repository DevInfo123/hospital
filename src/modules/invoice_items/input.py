from typing import Optional

import strawberry


@strawberry.input(description="Invoice Input")
class InvoiceItemInput:
    guid: Optional[str] = None
    name: str
    invoice_id: int
    quantity: int
    price: float
    discount: Optional[float] = 0
    insurance_coverage: Optional[float] = 0
    total_amount: float
    reference: str
