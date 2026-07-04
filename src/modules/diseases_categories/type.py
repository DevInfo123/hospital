from typing import Optional

import strawberry


@strawberry.type(description="Disease Category Node")
class DiseaseCategoryNode:
    guid: str
    name: str
    description: Optional[str] = None
