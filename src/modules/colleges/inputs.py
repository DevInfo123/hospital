from typing import Optional

import strawberry


@strawberry.input(description="Department Input")
class DepartmentInput:
    guid: Optional[str] = None
    name: str
    code: str
    college_guid: str
    description: Optional[str] = None


@strawberry.input
class DepartmentIn:
    guid: Optional[str] = None
    name: str
    code: str
    college_id: int
    description: Optional[str] = None
