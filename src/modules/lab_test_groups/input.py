from typing import Optional

import strawberry


@strawberry.input(description="Lab Test Group Input")
class LabTestGroupInput:
    guid: Optional[str] = None
    name: str
    file_to: str
