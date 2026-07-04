from typing import Optional

import strawberry


@strawberry.input
class DispensingZoneStockIn:
    guid: Optional[str] = None
    dispensing_zone_id: int
    inventory_id: int
    balance: int
    min_balance: Optional[int] = 0


@strawberry.input
class UpdateDispensingZoneStockIn:
    guid: str
    balance: int
