from sqlalchemy import Column, String, Integer, ForeignKey, UniqueConstraint, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingClinicalNoteModel(BaseModel):
    __tablename__ = 'patient_visiting_clinical_notes'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"))
    clinical_note = Column(Text, nullable=False)


