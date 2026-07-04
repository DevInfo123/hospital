from typing import Optional, List
import strawberry


@strawberry.input(description="Patient Visiting Lab Test Input")
class PatientVisitingLabTestInput:
    guid: Optional[str] = None
    rch_usage: Optional[bool] = False
    visiting_guid: str
    lab_test_guid: str
    items: List[str]


@strawberry.input(description="Lab Test Input")
class PatientVisitingLabTestIn:
    guid: Optional[str] = None
    campus_reference: Optional[str] = None
    rch_usage: bool
    visiting_id: int
    lab_test_id: int


@strawberry.input(description="Update Lab Test Result Input")
class UpdateLabTestResultInput:
    guid: str
    result: str
    is_positive: bool
    status: bool
    # disease_guids: Optional[List[str]] = None

@strawberry.input(description="Confirm Lab Test Disease Input")
class ConfirmVisitingDiseaseInput:
    visiting_guid: str
    disease_guids: Optional[List[str]] = None