from typing import Optional

import strawberry


@strawberry.type(description="Dosage Node")
class DosageNode:
    guid: str
    name: str
    quantity: int
    instructions: Optional[str] = None
