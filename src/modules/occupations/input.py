from typing import Optional

import strawberry


@strawberry.input(description="Occupation Input")
class OccupationInput:
    guid: Optional[str] = None
    name: str
