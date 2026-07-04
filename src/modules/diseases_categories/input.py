from typing import Optional

import strawberry


@strawberry.input(description="Disease Category Input")
class DiseaseCategoryInput:
    guid: Optional[str] = None
    name: str
    description: Optional[str] = None
