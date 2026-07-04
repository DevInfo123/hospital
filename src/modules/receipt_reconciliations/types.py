from typing import Optional, List

import strawberry


@strawberry.type(description="Receipt Reconciliation Node")
class ReceiptReconciliationNode:
    guid: str
    number: str
    reconciliation_date: str
    status: str
    control_number: Optional[str] = None
    document: Optional[str] = None
