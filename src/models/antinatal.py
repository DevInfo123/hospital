from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255

class AntinatalModel(BaseModel):
    __tablename__ = 'antinatal'

    patient_id: int = Column(Integer, ForeignKey("patients.id"))
    pregnant_height: float = Column(Float, nullable=False)
    gestational_age: float = Column(Float, nullable=True, default=0)

