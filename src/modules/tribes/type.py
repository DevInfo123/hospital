from typing import Optional

import strawberry


@strawberry.type(description="Tribe Node")
class TribeNode:
    guid: Optional[str] = None
    name: str
