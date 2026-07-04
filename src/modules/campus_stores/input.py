from typing import Optional

import strawberry


@strawberry.input
class CampusStoreIn:
    guid: Optional[str] = None
    campus_guid: str
    inventory_id: int
    balance: int


@strawberry.input
class UpdateCampusStoreIn:
    guid: str
    balance: int
