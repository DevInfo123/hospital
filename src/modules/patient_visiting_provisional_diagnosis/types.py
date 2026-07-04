from typing import Optional

import strawberry

from src.modules.diseases.type import DiseaseNode


@strawberry.type(description="Patient Visiting Provisional Diagnosis Node")
class PatientVisitingProvisionalDiagnosisNode:
    guid: str
    disease: DiseaseNode
