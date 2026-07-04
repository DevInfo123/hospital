from typing import Optional, List

import strawberry

from src.helpers.strawberry_types import CampusNode
from src.modules.store_distribution_list.types import StoreDistributionListNode


@strawberry.type(description="Store Distribution Node")
class StoreDistributionNode:
    guid: Optional[str] = None
    number: str
    created_at: str
    status: str
    campus: Optional[CampusNode] = None
    distribution_items: List[StoreDistributionListNode]


@strawberry.type(description="Store Campus Distribution Node")
class StoreCampusDistributionNode:
    guid: Optional[str] = None
    number: str
    created_at: str
    status: str
    campus: Optional[CampusNode] = None
    distribution_items: List[StoreDistributionListNode]
