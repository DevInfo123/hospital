from sqlalchemy import Column, String, Integer, ForeignKey

from src.helpers.models import BaseModel


class WorkflowProcessLogModel(BaseModel):
    __tablename__ = 'workflow_process_logs'

    workflow_id: int = Column(Integer, ForeignKey("workflows.id"))
    current_status = Column(String, nullable=False, unique=False)
    process = Column(String, nullable=False)
    reason = Column(String, nullable=True)
