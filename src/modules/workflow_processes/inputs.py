from typing import Optional

import strawberry


@strawberry.input(description="WorkflowProcess Input")
class WorkflowProcessInput:
    guid: Optional[str] = None
    workflow_guid: str
    previous_status: str
    next_status: str
    authority: str
    description: Optional[str] = None
    allow_update: Optional[bool] = False
    button_name: str
    is_final: Optional[bool] = False
    is_initial: Optional[bool] = False
    creator_can_forward: Optional[bool] = False


@strawberry.input(description="WorkflowProcess Input")
class WorkflowProcessIn:
    guid: Optional[str] = None
    workflow_id: id
    previous_status: str
    authority: str
    button_name: str
    next_status: str
    description: Optional[str] = None
    allow_update: Optional[bool] = False
    is_final: Optional[bool] = False
    is_initial: Optional[bool] = False
    creator_can_forward: Optional[bool] = False
