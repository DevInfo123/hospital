from typing import Optional

import strawberry


@strawberry.type(description="Referral Type Node")
class ReferralTypeNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None
