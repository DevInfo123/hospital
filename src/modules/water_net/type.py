from typing import Optional

import strawberry


@strawberry.type(description="WaterNet Node")
class WaterNetNode:
    guid: str
    title: str
    full_name: str
    country: str
    phone_number: str
    participant_number: str
