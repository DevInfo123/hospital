import strawberry
from src.modules.inventories.types import InventoryNode


@strawberry.type(description="Medication Material Node")
class MedicationMaterialNode:
    guid: str
    material: InventoryNode
    quantity: int
