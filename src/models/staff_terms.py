from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class StaffTermModel(BaseModel):
    __tablename__ = 'staff_terms'

    name: str = Column(String, nullable=False, unique=True)
    description: str = Column(String, nullable=True)

    default_key = 'name'
