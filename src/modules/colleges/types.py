from typing import Optional

import strawberry


@strawberry.type(description="Campus Node")
class CampNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None


@strawberry.type(description="College Node")
class CNode:
    guid: str
    name: str
    code: str
    campus: CampNode
    description: Optional[str] = None


@strawberry.type(description="Department Node")
class DepartmentNode:
    guid: str
    name: str
    code: str
    college: CNode
    description: Optional[str] = None
