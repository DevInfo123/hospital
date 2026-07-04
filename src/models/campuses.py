from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class CampusModel(BaseModel):
    __tablename__ = 'campuses'

    name: str = Column(String, nullable=False, unique=True)
    code: str = Column(String, nullable=False, unique=True)
    description: str = Column(String, nullable=True)

    default_key = "name"
