from typing import Optional

import strawberry


@strawberry.input()
class WorkingPerformanceIn:
    guid: Optional[str] = None
    visiting_id: int
    performance_date: str

