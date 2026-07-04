from typing import Optional

import strawberry

from src.helpers.strawberry_types import CampusNode


@strawberry.type(description="Dispensing Zone Node")
class DispensingZoneNode:
    guid: str
    name: str
    campus_name: Optional[str] = "MMC"
    inventory_type: str
    campus: CampusNode
