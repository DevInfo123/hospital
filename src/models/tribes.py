from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class TribeModel(BaseModel):
    __tablename__ = 'tribes'

    name: str = Column(String, nullable=False, unique=True)
    default_key = 'name'
