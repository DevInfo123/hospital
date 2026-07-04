from typing import Optional

import strawberry


@strawberry.input(description="Dosage Input")
class DosageInput:
    guid: Optional[str] = None
    name: str
    quantity: int
    instructions: Optional[str] = None
