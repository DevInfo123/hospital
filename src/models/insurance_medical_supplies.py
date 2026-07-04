from sqlalchemy import Column, Integer, ForeignKey, Date, Boolean, Float, String
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InsuranceMedicalSupplyModel(BaseModel):
    __tablename__ = 'insurance_medical_supplies'

    medical_supply_id = Column(Integer, ForeignKey('medical_supplies.id'), nullable=False)
    insurance_id = Column(Integer, ForeignKey('insurances.id'), nullable=False)
    price = Column(Float, nullable=False)
    next_due_days = Column(Integer, nullable=True, default=0)
    code = Column(String, nullable=True, default="")
    medical_supply = relationship("MedicalSupplyModel", backref=None, lazy='joined')

