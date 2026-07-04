from typing import Optional

import strawberry

from src.helpers.strawberry_types import CampusNode


@strawberry.type(description="Patient Visiting Service Node")
class MedicalSupplyNode:
    guid: str
    name: str
    code: str
    fee: float
    file_to: str
