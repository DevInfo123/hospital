from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255


class PatientVisitingVitalSignModel(BaseModel):
    __tablename__ = 'patient_visiting_vital_signs'

    visiting_id: int = Column(Integer, ForeignKey("patient_visiting.id"))
    height: float = Column(Float, nullable=True)
    weight: float = Column(Float, nullable=True)
    temperature: float = Column(Float, nullable=True)
    blood_pressure: str = Column(String, nullable=True)
    rp: str = Column(String, nullable=True)
    pr: str = Column(String, nullable=True)
    body_mass_index: str = Column(String, nullable=True)

    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')