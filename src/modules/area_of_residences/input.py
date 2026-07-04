from typing import Optional

import strawberry


@strawberry.input(description="Area Of Residence Input")
class AreaOfResidenceInput:
    guid: Optional[str] = None
    name: str
    code: int