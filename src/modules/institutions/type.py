from typing import Optional

import strawberry


@strawberry.type(description="Institution Node")
class InstitutionNode:
    guid: str
    name: str
    code: str
    email: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
