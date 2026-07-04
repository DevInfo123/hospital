from typing import Optional

import strawberry


@strawberry.input(description="Insurance Input")
class InsuranceInput:
    guid: Optional[str] = None
    name: str
    code: str
    consultation_fee: Optional[float] = 0
    description: Optional[str] = None
    require_card_number: bool
    require_reason: bool
