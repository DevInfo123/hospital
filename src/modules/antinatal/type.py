from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy


@strawberry.type(description="Antinatal Node")
class AntinatalNode:
    guid: str
    created_at: str
    pregnant_height: float
    gestational_age: int
    creator: Optional[CreatedBy] = None
