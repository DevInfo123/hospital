from typing import Optional
import strawberry
from src.helpers.strawberry_types import CreatedBy
from src.modules.dosages.type import DosageNode
from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Patient Visiting Medication Node")
class PatientVisitingMedicationNode:
    guid: str
    status: bool
    balance: float
    quantity: Optional[int] = 0
    dosage: DosageNode
    creator: CreatedBy
    updater: Optional[CreatedBy] = None
    medicine: InventoryNode
