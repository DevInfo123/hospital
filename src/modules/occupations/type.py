from typing import Optional

import strawberry


@strawberry.type(description="Occupation Node")
class OccupationNode:
    guid: Optional[str] = None
    name: str
