from typing import Optional, List
import strawberry


@strawberry.input(description="Lab Test Disease Input")
class LabTestDiseaseInput:
    guid: Optional[str] = None
    items: List[str]
    lab_test_guid: str


@strawberry.input(description="Lab Test Disease Input")
class LabTestDiseaseIn:
    guid: Optional[str] = None
    disease_id: int
    lab_test_id: int
