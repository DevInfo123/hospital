from sqlalchemy import Column, String

from src.helpers.models import BaseModel


class WorkflowsModel(BaseModel):
    __tablename__ = 'workflows'

    name = Column(String, nullable=False, unique=True)
    service = Column(String, nullable=False)
    description = Column(String, nullable=True)
