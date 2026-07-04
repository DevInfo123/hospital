from typing import Optional

import strawberry


@strawberry.input(description="Antinatal Input")
class AntinatalInput:
    guid: Optional[str] = None
    pregnant_height: float
    gestational_age: int
    patient_guid: str

@strawberry.input(description="Antinatal Input")
class AntinatalIn:
    guid: Optional[str] = None
    pregnant_height: float
    gestational_age: int
    patient_id: int