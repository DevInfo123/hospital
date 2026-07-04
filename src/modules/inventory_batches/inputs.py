from typing import Optional, List

import strawberry

from src.modules.inventory_batch_list.inputs import InventoryBatchListInput


@strawberry.input(description="Inventory Batch Input")
class InventoryBatchInput:
    guid: Optional[str] = None
    batch_number: str
    received_date: str
    provider: str
    status: str
    items: List[InventoryBatchListInput]

@strawberry.input(description="Inventory Batch Input")
class ImportInventoryBatchInput:
    guid: Optional[str] = None
    batch_number: str
    provider: Optional[str] = None
    received_date: str
    status: Optional[str] = None
    base64ExcelFile: str


@strawberry.input()
class InventoryBatchIn:
    guid: Optional[str] = None
    batch_number: str
    received_date: str
    status: str
    provider: Optional[str] = None
