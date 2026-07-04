from typing import Optional, List

import strawberry

from src.helpers.strawberry_types import CreatedBy
from src.modules.lab_tests.types import LabTestNode

@strawberry.type(description="Patient Visiting Lab Test Node")
class PatientVisitingLabTestNode:
    guid: str
    status: bool
    result: Optional[str] = None
    is_positive: bool
    creator: CreatedBy
    updater: Optional[CreatedBy] = None
    lab_test: LabTestNode
