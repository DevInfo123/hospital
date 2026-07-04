from typing import Optional, List
import strawberry


@strawberry.input()
class PatientVisitingMedicationListInput:
    stock_guid: str
    dosage_guid: str


@strawberry.input(description="Patient Visiting Medication Input")
class PatientVisitingMedicationInput:
    guid: Optional[str] = None
    rch_usage: Optional[bool] = False
    visiting_guid: str
    campus_reference: Optional[str] = None
    items: List[PatientVisitingMedicationListInput]


@strawberry.input(description="Medication Input")
class PatientVisitingMedicationIn:
    guid: Optional[str] = None
    visiting_id: int
    inventory_id: int
    dosage_id: int
    balance_dispensed: Optional[int] = 0
    campus_reference: Optional[str] = None


@strawberry.input()
class UpdatePatientVisitingMedicationIn:
    rch_usage: Optional[bool] = False
    guid: List[str]


@strawberry.input()
class UpdatePatientVisitingMedicationStatusIn:
    guid: str
    status: bool
