from typing import Optional

import strawberry


@strawberry.input()
class MedicalSupplyInput:
    guid: Optional[str] = None
    name: str
    code: str
    fee: float
    file_to: str
