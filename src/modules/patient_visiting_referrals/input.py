from typing import Optional
import strawberry


@strawberry.input(description="patient visiting referrals Input")
class PatientVisitingReferralInput:
    guid: Optional[str] = None
    institution_guid: str
    reason: str
    referral_type_guid: str
    visiting_guid: str

@strawberry.input(description="patient visiting referrals Input")
class PatientVisitingReferralIn:
    guid: Optional[str] = None
    visiting_id: int
    referral_type_id: int
    institution_id: int
    reason: str