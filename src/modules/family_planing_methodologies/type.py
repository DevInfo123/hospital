from typing import Optional

import strawberry


@strawberry.type(description="FamilyPlaningMethodology Node")
class FamilyPlaningMethodologyNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None
