from typing import Optional, List
import strawberry


@strawberry.input(description="Patient Visiting Medication Input")
class PatientVisitingProcedureInput:
    guid: Optional[str] = None
    visiting_guid: str
    medical_supply_guid: str
    notes: str


@strawberry.input(description="Medication Input")
class PatientVisitingProcedureIn:
    guid: Optional[str] = None
    visiting_id: int
    medical_supply_id: int

@strawberry.input()
class PatientVisitingProcedureReportIn:
    guid: Optional[str] = None
    procedure_id: int
    remark: str

@strawberry.input()
class PatientVisitingProcedureReportInput:
    guid: Optional[str] = None
    procedure_guid: str
    remark: str

@strawberry.input()
class UpdatePatientVisitingProcedureIn:
    guid: List[str]


@strawberry.input()
class UpdatePatientVisitingProcedureStatusIn:
    guid: str
    status: bool
