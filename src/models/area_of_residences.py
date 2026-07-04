from sqlalchemy import Column, String, Integer
from src.helpers.models import BaseModel


class AreaOfResidenceModel(BaseModel):
    __tablename__ = 'area_of_residences'

    name: str = Column(String, nullable=False, unique=False)
    code: int = Column(Integer, nullable=True,unique=False)
    default_key = 'name'
