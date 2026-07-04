from typing import Optional

import strawberry


@strawberry.input(description="Receipt Input")
class ReceiptInput:
    guid: Optional[str] = None
    invoice_guid: str
    amount: float


@strawberry.input()
class ReceiptIn:
    guid: Optional[str] = None
    invoice_id: int
    number: str
    recon_status: Optional[bool] = False
    amount: float
    campus: str
