from typing import Optional
import strawberry


@strawberry.input(description="patient visiting referrals Input")
class PostnatalInput:
    guid: Optional[str] = None
    patient_guid: str
    mother_full_name: str
    is_mother_hiv_tested: bool
    is_mother_pp_tested: bool
    is_given_deworming_medication: bool

@strawberry.input(description="patient visiting referrals Input")
class PostnatalIn:
    guid: Optional[str] = None
    patient_id: int
    mother_full_name: str
    is_mother_hiv_tested: bool
    is_mother_pp_tested: bool
    is_given_deworming_medication: bool