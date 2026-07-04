from typing import Optional

import strawberry


@strawberry.type(description="Work Flow Node")
class WorkFlowNode:
    guid: str
    name: str
    service: str
    description: Optional[str] = None
