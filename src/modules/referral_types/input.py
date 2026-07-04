from typing import Optional

import strawberry


@strawberry.input(description="ReferralType Input")
class ReferralTypeInput:
    guid: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
