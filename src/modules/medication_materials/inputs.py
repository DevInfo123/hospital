from typing import Optional
import strawberry


@strawberry.input(description="Medication Material Input")
class MedicationMaterialInput:
    guid: Optional[str] = None
    inventory_guid: str
    material_guid: str
    quantity: int


@strawberry.input(description="Medication Material Input")
class MedicationMaterialIn:
    guid: Optional[str] = None
    inventory_id: int
    material_id: int
    quantity: int
