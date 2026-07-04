from datetime import datetime
from typing import Optional

import strawberry


@strawberry.type(description="Insurance Node")
class InsuranceNode:
    guid: str
    name: str
    code: str
    consultation_fee: float
    description: Optional[str] = None
    require_card_number: Optional[bool] = False
    require_reason: Optional[bool] = False
    created_at: Optional[datetime] = None
