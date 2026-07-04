from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class MeasureUnitModel(BaseModel):
    __tablename__ = 'measure_units'

    name: str = Column(String, nullable=False, unique=True, index=True)
    code: str = Column(String, nullable=False, unique=True)
    description: str = Column(String, nullable=True)
