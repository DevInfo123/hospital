from typing import Optional

import strawberry

from src.modules.diseases.type import DiseaseNode


@strawberry.type(description="Patient Visiting Lab Test Disease Node")
class PatientVisitingDiseaseNode:
    guid: str
    disease: DiseaseNode
