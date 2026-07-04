from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.invoices.type import InvoiceNode


@strawberry.type(description="Receipt Node")
class ReceiptNode:
    guid: str
    invoice: InvoiceNode
    number: str
    recon_status: bool
    amount: float
    creator: Optional[CreatedBy] = None
    created_at: str


@strawberry.type(description="Collection Node")
class CollectionNode:
    name: str
    amount: float


