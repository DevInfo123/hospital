from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class OccupationModel(BaseModel):
    __tablename__ = 'occupations'

    name: str = Column(String, nullable=False, unique=True)
    default_key = 'name'
