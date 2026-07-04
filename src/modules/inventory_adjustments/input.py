from typing import Optional

import strawberry


@strawberry.input
class InventoryAdjustmentInput:
    guid: Optional[str] = None
    campus_store_guid: Optional[str] = None
    dispensing_zone_stock_guid: Optional[str] = None
    inventory_guid: Optional[str] = None
    quantity: int
    remark: str
    status: Optional[str] = None

@strawberry.input
class InventoryAdjustmentIn:
    guid: Optional[str] = None
    campus_store_id: Optional[int] = None
    dispensing_zone_id: Optional[int] = None
    inventory_id: Optional[int] = None
    balance: int
    number: str
    quantity: int
    status: Optional[str] = None
    campus_guid: Optional[str] = None
    request_from: str
    remark: str

