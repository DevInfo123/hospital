from typing import Optional

import strawberry

from src.modules.area_of_residences.type import AreaOfResidenceNode


@strawberry.type(description="Patient Node")
class PatientNode:
    guid: str
    card_number: str
    first_name: str
    last_name: str
    gender: str
    middle_name: Optional[str] = None
    date_of_birth: str
    residence_area: AreaOfResidenceNode
    marital_status: str
    occupation: str
    tribe: str
    citizenship: str
    phone_number: str
