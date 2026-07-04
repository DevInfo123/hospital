from typing import Optional, List

import strawberry

from src.modules.invoices.type import InvoiceNode


@strawberry.type(description="Insurance Claim Node")
class InsuranceClaimNode:
    guid: str
    amount: float
    invoice: InvoiceNode
    recon_status: bool
