from typing import Optional

import strawberry

from src.helpers.strawberry_types import CampusNode


@strawberry.type(description="Patient Visiting Service Node")
class PatientVisitingServiceNode:
    guid: str
    name: str
    consultation_fee: float
    file_to: str
