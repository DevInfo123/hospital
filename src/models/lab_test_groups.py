from sqlalchemy import Column, String, Float, Boolean
from src.helpers.models import BaseModel


class LabTestGroupModel(BaseModel):
    __tablename__ = 'laboratory_test_groups'

    name: str = Column(String, nullable=False, unique=True, index=True)
    file_to: str = Column(String, nullable=False)

