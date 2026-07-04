from typing import Optional

import strawberry


@strawberry.input(description="Inventory Order List Input")
class ReceiptReconciliationItemIn:
    guid: Optional[str] = None
    receipt_id: int
    receipt_reconciliation_id: int
