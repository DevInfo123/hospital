from typing import Optional

import strawberry

from src.helpers.strawberry_input import validate_fields


@strawberry.input(description="Patient Input")
class PatientInput:
    guid: Optional[str] = None
    first_name: str
    middle_name: Optional[str] = None
    last_name: str
    phone_number: str
    gender: str
    date_of_birth: str
    marital_status: str
    citizenship: str
    occupation: str
    tribe: str
    area_of_residence_guid: str


@strawberry.input()
class PatientIn:
    guid: Optional[str] = None
    first_name: str
    card_number: str
    middle_name: Optional[str] = None
    last_name: str
    phone_number: str
    gender: str
    date_of_birth: str
    marital_status: str
    citizenship: str
    occupation: str
    tribe: str
    full_name: str
    area_of_residence_id: int

    def validate(self):
        validate_fields(self, 'first_name', 'last_name', 'gender', 'phone_number')
