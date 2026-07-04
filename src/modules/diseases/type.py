from typing import Optional

import strawberry

from src.modules.diseases_categories.type import DiseaseCategoryNode


@strawberry.type(description="Disease Node")
class DiseaseNode:
    guid: str
    name: str
    short_name: str
    category: Optional[DiseaseCategoryNode] = None
    description: Optional[str] = None
