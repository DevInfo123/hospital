from typing import Optional, List

import strawberry


@strawberry.input(description="Inventory Order Input")
class ReceiptReconciliationInput:
    guid: Optional[str] = None
    control_number: int


@strawberry.input()
class ReceiptReconciliationIn:
    guid: Optional[str] = None
    number: str
    reconciliation_date: str
    status: str
    amount: float
    campus: str


@strawberry.input()
class UpdateReceiptReconciliationInput:
    guid: Optional[str] = None
    control_number: str
    document: Optional[str] = None


@strawberry.input()
class UpdateReceiptReconciliationIn:
    guid: Optional[str] = None
    control_number: int
    document: Optional[str] = None


@strawberry.input()
class UpdateReceiptReconciliationControlNumberIn:
    guid: str
    control_number: int
