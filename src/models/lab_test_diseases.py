from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class LabTestDiseaseModel(BaseModel):
    __tablename__ = 'lab_test_diseases'

    lab_test_id = Column(Integer, ForeignKey('laboratory_tests.id'), nullable=False)
    disease_id = Column(Integer, ForeignKey('diseases.id'), nullable=False)
    disease = relationship("DiseaseModel", backref=None, lazy='joined')
