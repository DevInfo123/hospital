from typing import Optional

import strawberry


@strawberry.input(description="WaterNet Input")
class WaterNetInput:
    guid: Optional[str] = None
    title: str
    full_name: str
    country: str
    phone_number: str
    participant_number: str
