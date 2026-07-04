from typing import Optional

import strawberry


@strawberry.input(description="Store Distribution List Input")
class StoreDistributionListInput:
    guid: Optional[str] = None
    batch_item_guid: str
    quantity: int
    selling_price: float


@strawberry.input(description="Store Distribution List Input")
class StoreDistributionListIn:
    guid: Optional[str] = None
    batch_list_id: int
    distribution_id: int
    quantity: int
    balance: int
    selling_price: float