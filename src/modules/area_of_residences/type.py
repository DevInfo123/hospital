from typing import Optional

import strawberry


@strawberry.type(description="Occupation Node")
class AreaOfResidenceNode:
    guid: str
    name: str
    code: int
