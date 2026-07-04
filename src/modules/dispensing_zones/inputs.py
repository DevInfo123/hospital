from typing import Optional

import strawberry


@strawberry.input(description="DispensingZone Input")
class DispensingZoneInput:
    guid: Optional[str] = None
    name: str
    inventory_type: Optional[str] = None
    campus_guid: str


@strawberry.input(description="DispensingZone Input")
class DispensingZoneIn:
    guid: Optional[str] = None
    name: str
    campus_name: str
    inventory_type: Optional[str] = None
    campus_guid: str
