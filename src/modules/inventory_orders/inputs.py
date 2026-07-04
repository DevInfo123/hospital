from typing import Optional, List

import strawberry

from src.modules.inventory_order_list.inputs import InventoryOrderListInput


@strawberry.input(description="Inventory Order Input")
class InventoryOrderInput:
    guid: Optional[str] = None
    dispensing_zone: str
    items: List[InventoryOrderListInput]

@strawberry.input(description="Import Inventory Order Input")
class ImportInventoryOrderInput:
    guid: Optional[str] = None
    dispensing_zone: str
    base64ExcelFile: str

@strawberry.input()
class InventoryOrderIn:
    guid: Optional[str] = None
    number: str
    dispensing_zone_id: int
    status: str


@strawberry.input()
class UpdateInventoryOrderIn:
    guid: Optional[str] = None
    dispensing_zone_id: str


@strawberry.input(description="Inventory Order Analysis Input")
class InventoryOrderAnalysisInput:
    order_item_guid: str
    item_name: str
    quantity_available: int
    requested_quantity: int
    acceptable_quantity: int
    dispensing_stock_available: int


@strawberry.input()
class OrderListInput:
    item_guid: str
    quantity: int


@strawberry.input()
class ApproveInventoryOrderInput:
    guid: str
    status: str
    items: List[OrderListInput]
    reason: Optional[str] = None
