from typing import Optional

import strawberry


@strawberry.input(description="Family Planing Input")
class FamilyPlaningInput:
    guid: Optional[str] = None
    is_first_pregnancy: bool
    number_of_pregnancy: int
    number_of_children: int
    number_of_safe_delivery: int
    number_of_death_before_delivery: int
    methodology_guid: str
    patient_guid: str

@strawberry.input(description="Family Planing Input")
class FamilyPlaningIn:
    guid: Optional[str] = None
    methodology_id: int
    patient_id: int
    is_first_pregnancy: bool
    number_of_pregnancy: int
    number_of_children: int
    number_of_safe_delivery: int
    number_of_death_before_delivery: int