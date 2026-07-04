from typing import Optional

import strawberry


@strawberry.input(description="Insurance Claim Input")
class InsuranceClaimInput:
    guid: Optional[str] = None
    amount: float
    invoice_id: int
    recon_status: Optional[bool] = False
