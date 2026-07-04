from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.family_planing_methodologies.type import FamilyPlaningMethodologyNode


@strawberry.type(description="FamilyPlaning Node")
class FamilyPlaningNode:
    guid: str
    is_first_pregnancy: bool
    number_of_pregnancy: int
    number_of_children: int
    number_of_safe_delivery: int
    number_of_death_before_delivery: int
    methodology: Optional[FamilyPlaningMethodologyNode] = None
    creator: Optional[CreatedBy] = None
