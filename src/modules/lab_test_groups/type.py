from typing import Optional

import strawberry


@strawberry.type(description="Lab Test Group Node")
class LabTestGroupNode:
    guid: str
    name: str
    file_to: str
