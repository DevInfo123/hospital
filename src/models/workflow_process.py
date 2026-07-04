from sqlalchemy import Column, Integer, ForeignKey, String, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class WorkflowProcessModel(BaseModel):
    __tablename__ = 'workflow_process'

    workflow_id: int = Column(Integer, ForeignKey("workflows.id"))
    previous_status = Column(String, nullable=False)
    next_status = Column(String, nullable=False)
    description = Column(String, nullable=False)
    authority = Column(String, nullable=True)
    button_name = Column(String, nullable=True)

    allow_update: bool = Column(Boolean, default=False)  # Indicates if updates are allowed
    is_final: bool = Column(Boolean, default=False)  # Restricts the process if True
    is_initial: bool = Column(Boolean, default=False)
    creator_can_forward: bool = Column(Boolean, default=False)  # Only creator can forward

    workflow = relationship("WorkflowsModel", uselist=False, lazy='joined')
