from typing import Optional

import strawberry


@strawberry.input(description="Clinical Note Input")
class ClinicalNoteInput:
    guid: Optional[str] = None
    clinical_note: str
    visiting_guid: str


@strawberry.input(description="Clinical Note Input")
class ClinicalNoteIn:
    guid: Optional[str] = None
    clinical_note: str
    visiting_id: int
