from datetime import datetime
from typing import Optional

import strawberry
from src.modules.institutions.type import InstitutionNode
from src.modules.referral_types.type import ReferralTypeNode


@strawberry.type(description="ReferralTypeNode")
class PatientVisitingReferralNode:
    guid: str
    institution: Optional[InstitutionNode] = None
    reason: str
    referral_type: Optional[ReferralTypeNode] = None
    created_at: Optional[datetime] = None
