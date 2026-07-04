from typing import Optional, List

import strawberry

from src.modules.medical_supplies.types import MedicalSupplyNode


@strawberry.type(description="Insurance Material Supply Node")
class InsuranceMedicalSupplyNode:
    guid: Optional[str] = None
    price: float
    code: str
    next_due_days: Optional[int] = None
    medical_supply: MedicalSupplyNode
