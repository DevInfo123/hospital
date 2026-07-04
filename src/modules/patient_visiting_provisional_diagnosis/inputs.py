from typing import Optional

import strawberry


@strawberry.input
class PatientVisitingProvisionalDiagnosisIn:
    guid: Optional[str] = None
    visiting_id: int
    disease_id: int
