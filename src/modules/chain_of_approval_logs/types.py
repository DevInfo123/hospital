from typing import Optional

import strawberry

from src.helpers.strawberry_types import CreatedBy


@strawberry.type(description="Process Log Node")
class ProcessLogsNode:
    current_status: str
    creator: CreatedBy
    created_at: str
    reason: Optional[str] = None
