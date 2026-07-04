from typing import Optional

import strawberry

from src.helpers.strawberry_types import CampusNode, CreatedBy


@strawberry.type(description="Patient Visiting Vital Sign Node")
class PatientVisitingVitalSignNode:
    guid: str
    height: float
    weight: float
    temperature: float
    blood_pressure: str
    rp: str
    pr: str
    body_mass_index: str
    creator: Optional[CreatedBy] = None
