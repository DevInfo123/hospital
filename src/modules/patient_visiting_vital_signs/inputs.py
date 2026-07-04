from typing import Optional

import strawberry


@strawberry.input(description="Patient Visiting Vital Sign Input")
class PatientVisitingVitalSignInput:
    guid: Optional[str] = None
    visiting_guid: str
    height: float
    weight: float
    temperature: float
    blood_pressure: str
    rp: Optional[str] = None
    pr: Optional[str] = None


@strawberry.input()
class PatientVisitingVitalSignIn:
    guid: Optional[str] = None
    visiting_id: int
    height: float
    weight: float
    temperature: float
    blood_pressure: str
    rp: str
    pr: str
    body_mass_index: str

