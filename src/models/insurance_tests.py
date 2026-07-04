from sqlalchemy import Column, Integer, ForeignKey, Date, Boolean, Float, String
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InsuranceTestModel(BaseModel):
    __tablename__ = 'insurance_tests'

    lab_test_id = Column(Integer, ForeignKey('laboratory_tests.id'), nullable=False)
    insurance_id = Column(Integer, ForeignKey('insurances.id'), nullable=False)
    price = Column(Float, nullable=False)
    next_due_days = Column(Integer, nullable=True, default=0)
    code = Column(String, nullable=True, default="")
    lab_test = relationship("LabTestModel", backref=None, lazy='joined')

