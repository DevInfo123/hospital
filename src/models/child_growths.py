from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255

class ChildGrowthModel(BaseModel):
    __tablename__ = 'child_growths'

    patient_id: int = Column(Integer, ForeignKey("patients.id"))
    rate_id: int = Column(Integer, ForeignKey("child_growth_rates.id"))
    weight: float = Column(Float, nullable=False)
    height: float = Column(Float, nullable=True, default=0)

    rate = relationship("ChildGrowthRateModel", backref=None, lazy='joined')
