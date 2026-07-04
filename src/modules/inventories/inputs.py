from typing import Optional

import strawberry


@strawberry.input(description="Inventory Input")
class InventoryInput:
    guid: Optional[str] = None
    name: str
    type: str
    min_quantity: int
    is_expired: Optional[bool] = False
    is_reusable: Optional[bool] = False
    require_material: Optional[bool] = False
    type: str
    used_once: Optional[bool] = False
    measure_unit_guid: str
    description: Optional[str] = None


@strawberry.input
class InventoryIn:
    guid: Optional[str] = None
    name: str
    is_expired: Optional[bool] = False
    is_reusable: Optional[bool] = False
    type: str
    used_once: Optional[bool] = False
    measure_unit_id: int
    min_quantity: int
    require_material: Optional[bool] = False
    description: Optional[str] = None


@strawberry.input
class UpdateInventoryBalanceIn:
    guid: str
    balance: int
