from sqlalchemy import Column, String, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingLabTestModel(BaseModel):
    __tablename__ = 'patient_visiting_laboratory_tests'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"))
    lab_test_id = Column(Integer, ForeignKey("laboratory_tests.id"))
    status = Column(Boolean, nullable=False, default=False)
    result = Column(String, nullable=True)
    campus_reference = Column(String, nullable=True)
    is_positive = Column(Boolean, nullable=True, default=False)
    rch_usage = Column(Boolean, nullable=True, default=False)
    lab_test = relationship("LabTestModel", backref=None, lazy='joined')
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')

