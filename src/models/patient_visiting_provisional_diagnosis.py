from sqlalchemy import Column, String, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingProvisionalDiagnosisModel(BaseModel):
    __tablename__ = 'patient_visiting_provisional_diagnosis'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"))
    disease_id = Column(Integer, ForeignKey("diseases.id"))
    disease = relationship("DiseaseModel", backref=None, lazy='joined')

