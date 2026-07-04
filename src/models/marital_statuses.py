from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class MaritalStatusModel(BaseModel):
    __tablename__ = 'marital_statuses'

    name: str = Column(String, nullable=False, unique=True)
    default_key = 'name'
