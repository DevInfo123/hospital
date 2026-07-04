from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class SalutationModel(BaseModel):
    __tablename__ = 'salutations'

    name: str = Column(String, nullable=False, unique=True)

    default_key = 'name'
