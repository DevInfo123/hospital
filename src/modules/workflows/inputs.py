from typing import Optional

import strawberry


@strawberry.input(description="WorkFlow Input")
class WorkFlowInput:
    guid: Optional[str] = None
    name: str
    service: str
    description: Optional[str] = None
