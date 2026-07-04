from typing import Optional

import strawberry


@strawberry.input(description="Inventory Batch List Input")
class InventoryBatchListInput:
    guid: Optional[str] = None
    inventory_guid: str
    expire_date: Optional[str] = None
    quantity: int
    buying_price: float
    selling_price: float


@strawberry.input(description="Inventory Batch List Input")
class InventoryBatchListIn:
    guid: Optional[str] = None
    batch_id: int
    inventory_id: int
    expire_date: Optional[str] = None
    quantity: int
    balance: int
    buying_price: float
    selling_price: float


@strawberry.input
class InventoryIn:
    guid: Optional[str] = None
    name: str
    code: str
    unit_id: int
    min_quantity: int
    description: Optional[str] = None
    is_full_distributed: Optional[bool] = False


@strawberry.input(description="Update Inventory Full Distributed List Input")
class UpdateInventoryBatchListInFullDistributedInput:
    guid: str
    is_full_distributed: bool

@strawberry.input(description="Update Inventory Batch Item Price Input")
class UpdateInventoryBatchListPriceInput:
    guid: str
    price: float