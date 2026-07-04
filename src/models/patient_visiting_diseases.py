from sqlalchemy import Column, String, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingDiseaseModel(BaseModel):
    __tablename__ = 'patient_visiting_diseases'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"))
    disease_id = Column(Integer, ForeignKey("diseases.id"))
    disease = relationship("DiseaseModel", backref=None, lazy='joined')
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')

