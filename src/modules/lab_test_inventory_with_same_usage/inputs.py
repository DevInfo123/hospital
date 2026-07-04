from typing import Optional, List

import strawberry


@strawberry.input()
class LabTestInventoryWithSameUsageInput:
    guid: Optional[str] = None
    priority_inventory_guid: str
    same_inventory_guid: str


@strawberry.input()
class LabTestInventoryWithSameUsageIn:
    guid: Optional[str] = None
    priority_inventory_id: int
    same_inventory_id: int

