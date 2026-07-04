from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientFileMovementModel(BaseModel):
    __tablename__ = 'patient_file_movements'

    visiting_id: int = Column(Integer, ForeignKey("patient_visiting.id"))
    # patient_id: int = Column(Integer, ForeignKey("patients.id"))
    file_from: str = Column(String, nullable=True)
    file_to: str = Column(String, nullable=True)
    is_received: bool = Column(Boolean, nullable=False, default=False)
    reference: str = Column(String, nullable=True)
    card_number: str = Column(String, nullable=True, default=None)
    campus_reference = Column(String, nullable=True)
    # visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')
    # visiting = relationship("PatientVisitingModel", backref="file_movements", lazy='joined')
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')
    # patient = relationship("PatientModel", backref=None, lazy='joined')