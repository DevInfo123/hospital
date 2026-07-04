from sqlalchemy import Column, String

from src.helpers.models import BaseModel


class ApprovalStatusModel(BaseModel):
    __tablename__ = 'approval_statuses'

    name = Column(String, nullable=False, unique=True)
    button_color = Column(String, default="", nullable=True)
    description = Column(String, nullable=False)
