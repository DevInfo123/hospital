import strawberry


@strawberry.type(description="Clinical Note Node")
class ClinicalNoteNode:
    guid: str
    clinical_note: str
