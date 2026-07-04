from typing import Optional, List
import strawberry
from src.helpers.strawberry_types import CreatedBy
from src.modules.medical_supplies.types import MedicalSupplyNode
from src.modules.patient_visitings.type import PatientVisitingNode


@strawberry.type(description="Patient Visiting Medication Node")
class PatientVisitingProcedureReportNode:
    guid: str
    remark: str
    creator: Optional[CreatedBy] = None



    
@strawberry.type(description="Patient Visiting Medication Node")
class PatientVisitingProcedureNode:
    guid: str
    created_at: str
    visiting: PatientVisitingNode
    medical_supply: MedicalSupplyNode
    reports: List[PatientVisitingProcedureReportNode]