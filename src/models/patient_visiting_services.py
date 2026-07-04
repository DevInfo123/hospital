from sqlalchemy import Column, String, Float, Boolean
from src.helpers.models import BaseModel


class PatientVisitingServiceModel(BaseModel):
    __tablename__ = 'patient_visiting_services'

    name: str = Column(String, nullable=False, unique=True, index=True)
    consultation_fee: float = Column(Float, nullable=False, default=0)
    file_to: str = Column(String, nullable=False)

