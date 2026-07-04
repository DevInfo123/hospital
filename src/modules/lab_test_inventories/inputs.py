from typing import Optional, List

import strawberry


@strawberry.input()
class LabTestInventoryListInput:
    guid: Optional[str] = None
    quantity: int
    inventory_guid: str


@strawberry.input(description="Lab Test Inventory Input")
class LabTestInventoryInput:
    guid: Optional[str] = None
    lab_test_guid: str
    items: List[LabTestInventoryListInput]


@strawberry.input(description="UpdateLab Test Inventory Input")
class LabTestInventoryItemInput:
    guid: str
    quantity: int


@strawberry.input()
class LabTestInventoryListIn:
    guid: Optional[str] = None
    quantity: int
    inventory_id: int
    lab_test_id: int

