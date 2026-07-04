from typing import Optional
import strawberry
from src.helpers.strawberry_types import CampusNode, CreatedBy
from src.modules.insurances.type import InsuranceNode
from src.modules.patient_visiting_services.types import PatientVisitingServiceNode
from src.modules.patients.type import PatientNode


@strawberry.type(description="Patient Visiting Node")
class PatientVisitingNode:
    guid: Optional[str] = None
    created_at: str
    campus: Optional[CampusNode] = None
    is_referred: Optional[bool] = False
    age: str
    patient: PatientNode
    discharge_status: bool
    service: PatientVisitingServiceNode
    insurance: InsuranceNode

@strawberry.type(description="Patient Exemption Node")
class PatientVisitingExemptionNode:
    guid: Optional[str] = None
    created_at: str
    insurance_reason: Optional[str] = None
    creator: Optional[CreatedBy] = None
    insurance_reason_approved_at: Optional[str] = None
    insurance_reason_rejected_at: Optional[str] = None
    insurance_reject_reason: Optional[str] = None
    insurance_reason_approved_by: Optional[str] = None
    insurance_reason_rejected_by: Optional[str] = None

@strawberry.type(description="PatientVisitingNode")
class PatientVisitingInsuranceSummaryNode:
    guid: str
    name: str
    total: float
    code: str