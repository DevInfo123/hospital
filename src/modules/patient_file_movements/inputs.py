from typing import Optional, List

import strawberry


@strawberry.input()
class PatientFileMovementIn:
    guid: Optional[str] = None
    file_from: str
    reference: str
    file_to: str
    visiting_id: int
    card_number: str
    is_received: Optional[bool] = False
    campus_reference: Optional[str] = None


@strawberry.input()
class FileMovementUpdateStatusIn:
    guid: Optional[str] = None
    is_received: bool

@strawberry.input()
class PatientFileMovementInput:
    guid: Optional[str] = None
    file_from: str
    reference: str
    file_to: str
    visiting_guid: int