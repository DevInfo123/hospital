from typing import Optional

import strawberry


@strawberry.input(description="Institution Input")
class InstitutionInput:
    guid: Optional[str] = None
    name: str
    code: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
