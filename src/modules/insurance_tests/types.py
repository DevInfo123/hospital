from typing import Optional, List

import strawberry

from src.modules.lab_tests.types import LabTestNode


@strawberry.type(description="Insurance Test Node")
class InsuranceTestNode:
    guid: Optional[str] = None
    price: float
    code: str
    next_due_days: Optional[int] = None
    lab_test: LabTestNode
