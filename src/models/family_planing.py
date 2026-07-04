from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255

class FamilyPlaningModel(BaseModel):
    __tablename__ = 'family_planing'

    patient_id: int = Column(Integer, ForeignKey("patients.id"))
    methodology_id: int = Column(Integer, ForeignKey("family_planing_methodologies.id"))
    is_first_pregnancy: bool = Column(Boolean, nullable=False)
    number_of_pregnancy: int = Column(Integer, nullable=False)
    number_of_children: int = Column(Integer, nullable=False)
    number_of_safe_delivery: int = Column(Integer, nullable=False)
    number_of_death_before_delivery: int = Column(Integer, nullable=False)

    methodology = relationship("FamilyPlaningMethodologyModel", backref=None, lazy='joined')
