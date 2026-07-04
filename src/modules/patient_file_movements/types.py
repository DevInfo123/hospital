from typing import Optional, List

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.patient_visitings.type import PatientVisitingNode


@strawberry.type(description="Patient File Movement Node")
class PatientFileMovementNode:
    guid: str
    created_at: str
    file_from: str
    file_to: str
    is_received: bool
    reference: str
    visiting: PatientVisitingNode
    creator: Optional[CreatedBy] = None
    # patient: PatientNode
