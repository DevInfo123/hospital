from typing import Optional

import strawberry


@strawberry.input(description="Patient Visiting Input")
class PatientVisitingInput:
    guid: Optional[str] = None
    age: str
    insurance_guid: str
    patient_guid: str
    service_guid: Optional[str] = None
    card_number: Optional[str] = None
    insurance_reason: Optional[str] = None
    is_student: bool
    is_staff: bool
    other_hospital_visit: bool


@strawberry.input(description="Patient Visiting Input")
class PatientVisitingIn:
    guid: Optional[str] = None
    age: str
    insurance_id: int
    patient_id: int
    service_id: int
    campus_guid: str
    is_student: bool
    is_staff: bool
    card_number: Optional[str] = None
    insurance_reason: Optional[str] = None
    is_new_visiting: bool
    other_hospital_visit: bool

@strawberry.input(description="Exemption Patient Visiting Input")
class PatientVisitingExemptionIn:
    guid: Optional[str] = None
    insurance_reason_approved_at: Optional[str] = None
    insurance_reason_rejected_at: Optional[str] = None
    insurance_reject_reason: Optional[str] = None
    insurance_reason_approved_by: Optional[str] = None
    insurance_reason_rejected_by: Optional[str] = None
