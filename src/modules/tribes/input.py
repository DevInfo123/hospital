from typing import Optional

import strawberry


@strawberry.input(description="Tribe Input")
class TribeInput:
    guid: Optional[str] = None
    name: str
