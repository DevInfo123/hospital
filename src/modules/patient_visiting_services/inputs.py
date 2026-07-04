from typing import Optional

import strawberry


@strawberry.input()
class PatientVisitingServiceInput:
    guid: Optional[str] = None
    name: str
    consultation_fee: float
    file_to: str
