from typing import Optional, List

import strawberry

from src.modules.store_distribution_list.inputs import StoreDistributionListInput


@strawberry.input(description="Store Distribution Input")
class StoreDistributionInput:
    guid: Optional[str] = None
    items: List[StoreDistributionListInput]

@strawberry.input(description="Store Distribution Input")
class ImportStoreDistributionInput:
    guid: Optional[str] = None
    base64ExcelFile: str

@strawberry.input()
class StoreDistributionIn:
    guid: Optional[str] = None
    number: str
    campus_guid: str
    status: str


@strawberry.input()
class UpdateStoreDistributionIn:
    guid: Optional[str] = None
    campus_guid: str
