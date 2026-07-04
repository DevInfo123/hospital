from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class CountryModel(BaseModel):
    __tablename__ = 'countries'

    name: str = Column(String, nullable=False, unique=True)
    code: str = Column(String, nullable=False, unique=True)
    default_key = 'name'
