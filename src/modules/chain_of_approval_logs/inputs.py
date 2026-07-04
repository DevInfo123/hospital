from typing import Optional

import strawberry


@strawberry.input(description="Workflow Process LogsInput")
class WorkflowProcessLogInput:
    guid: Optional[str] = None
    workflow_id: str
    current_status: str
    created_by: str
    process: str
    reason: Optional[str] = None
