from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class WorkingPerformanceModel(BaseModel):
    __tablename__ = 'working_performance'

    performance_date: str = Column(String, nullable=True)
    visiting_id: int = Column(Integer, ForeignKey('patient_visiting.id'), nullable=False)
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')


    default_key = "visiting.patient.card_number"