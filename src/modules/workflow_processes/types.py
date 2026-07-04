from typing import Optional, List

import strawberry

from src.helpers.strawberry_types import CreatedBy, StatusNode
from src.modules.chain_of_approval_logs.types import ProcessLogsNode


@strawberry.type(description="Workflow Process Node")
class WorkflowProcessNode:
    guid: str
    previous_status: str
    next_status: str
    description: Optional[str] = None
    authority: Optional[str] = None
    button_name: Optional[str] = None
    allow_update: Optional[bool] = None
    is_final: Optional[bool] = None
    is_initial: Optional[bool] = None
    creator_can_forward: Optional[bool] = None


@strawberry.type(description="Workflow Process Node")
class ProcessStatusNode:
    status: Optional[StatusNode] = None
    creator: Optional[CreatedBy] = None
    next_processes: Optional[List[WorkflowProcessNode]] = None
    logs: Optional[List[ProcessLogsNode]] = None
