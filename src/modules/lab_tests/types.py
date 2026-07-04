from datetime import datetime
from typing import Optional, List

import strawberry

from src.modules.lab_test_groups.type import LabTestGroupNode


@strawberry.type(description="Lab Test Node")
class LabTestNode:
    guid: str
    name: str
    description: str
    price: float
    is_blood_test: Optional[bool] = False
    require_high_blood: Optional[bool] = False
    rch_usage: Optional[bool] = False
    group: LabTestGroupNode
    created_at: Optional[datetime]
