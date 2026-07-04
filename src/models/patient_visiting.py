from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from src.helpers.models import BaseModel

STR_LEN: int = 255


class PatientVisitingModel(BaseModel):
    __tablename__ = 'patient_visiting'

    patient_id: int = Column(Integer, ForeignKey("patients.id"))
    campus_guid: str = Column(String, nullable=False)
    age: str = Column(String, nullable=False)
    card_number: str = Column(String, nullable=True, default="")
    insurance_reason: str = Column(String, nullable=True, default="")
    insurance_reason_approved_by: str = Column(String, nullable=True, default="")
    insurance_reason_approved_at: str = Column(DateTime, nullable=True)
    insurance_reject_reason: str = Column(String, nullable=True, default="")
    insurance_reason_rejected_by: str = Column(String, nullable=True, default="")
    insurance_reason_rejected_at: str = Column(DateTime, nullable=True)
    insurance_id: int = Column(Integer, ForeignKey("insurances.id"))
    service_id: int = Column(Integer, ForeignKey("patient_visiting_services.id"))
    patient = relationship("PatientModel", backref=None, lazy='joined')
    service = relationship("PatientVisitingServiceModel", backref=None, lazy='joined')
    insurance = relationship("InsuranceModel", backref=None, lazy='joined')
    # file_movements = relationship("PatientFileMovementModel", backref="visiting", lazy='joined')
    discharge_status: bool = Column(Boolean, default=False)
    is_student: bool = Column(Boolean, default=False)
    is_staff: bool = Column(Boolean, default=False)
    is_new_visiting: bool = Column(Boolean, default=False, nullable=True)
    is_referred: bool = Column(Boolean, default=False, nullable=True)
    other_hospital_visit: bool = Column(Boolean, default=False, nullable=True)
