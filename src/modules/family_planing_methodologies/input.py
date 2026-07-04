from typing import Optional

import strawberry


@strawberry.input(description="FamilyPlaningMethodology Input")
class FamilyPlaningMethodologyInput:
    guid: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
