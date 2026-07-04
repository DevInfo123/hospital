import strawberry

from src.helpers.strawberry_types import CampusNode


@strawberry.type(description="Patient Visiting Vital Sign Node")
class MyWorkingPerformanceNode:
    full_name: str
    patients: int
    total_patients: int
    percent: float
