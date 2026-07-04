from typing import Optional

import strawberry


@strawberry.input
class PatientVisitingDiseaseIn:
    guid: Optional[str] = None
    visiting_id: int
    disease_id: int


@strawberry.type(description="Collection Node")
class VisitingDiseaseSummaryNode:
    disease: str
    staff: int
    student: int
    others: int
    total: int
    staff_percentage: float
    student_percentage: float
    others_percentage: float
