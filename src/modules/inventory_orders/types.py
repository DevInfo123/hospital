from typing import Optional, List

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.dispensing_zones.types import DispensingZoneNode
from src.modules.inventories.types import InventoryNode
from src.modules.inventory_order_list.types import InventoryOrderListNode


@strawberry.type(description="Inventory OrderNode Node")
class InventoryOrderNode:
    guid: Optional[str] = None
    number: str
    created_at: str
    status: str
    dispensing_zone: DispensingZoneNode
    order_items: List[InventoryOrderListNode]
    creator: Optional[CreatedBy] = None


@strawberry.type(description="Inventory Order Analysis Node")
class InventoryOrderAnalysisNode:
    order_item_guid: str
    item_name: str
    quantity_available: int
    requested_quantity: int
    acceptable_quantity: int
    dispensing_stock_available: int

@strawberry.type(description="Inventory OrderNode Node")
class InventoryRecordNode:
    guid: Optional[str] = None
    quantity: int
    created_at: str
    balance: int
    inventory: InventoryNode
    type: str
    reference: str
    description: str