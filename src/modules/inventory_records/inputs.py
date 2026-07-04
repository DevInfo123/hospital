from typing import Optional

import strawberry


@strawberry.input(description="Inventory Record Input")
class InventoryRecordInput:
    guid: Optional[str] = None
    inventory_id: int
    description: str
    quantity: int
    campus_guid: Optional[str] = None
    dispensing_id: Optional[int] = None
    balance: int
    type: str
    reference: str

