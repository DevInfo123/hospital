from typing import Optional

import strawberry


@strawberry.input(description="Disease Input")
class DiseaseInput:
    guid: Optional[str] = None
    name: str
    short_name: str
    category_guid: str
    description: Optional[str] = None

@strawberry.input(description="Disease Input")
class DiseaseIn:
    guid: Optional[str] = None
    name: str
    category_id: int
    short_name: str
    description: Optional[str] = None