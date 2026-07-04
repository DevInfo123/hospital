from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255

class PostnatalModel(BaseModel):
    __tablename__ = 'postnatal'

    patient_id: int = Column(Integer, ForeignKey("patients.id"))
    mother_full_name: str = Column(String, nullable=False)
    is_mother_hiv_tested: bool = Column(Boolean, nullable=False)
    is_mother_pp_tested: int = Column(Integer, nullable=False)
    is_given_deworming_medication: int = Column(Integer, nullable=False)

