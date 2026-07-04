from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255


class PatientModel(BaseModel):
    __tablename__ = 'patients'

    card_number: str = Column(String, unique=True, nullable=False)
    first_name: str = Column(String, nullable=False)
    middle_name: str = Column(String, nullable=True)
    last_name: str = Column(String, nullable=False)
    full_name: str = Column(String, nullable=True)
    phone_number: str = Column(String, nullable=True)
    gender: str = Column(String, nullable=False)
    marital_status: str = Column(String, nullable=False)
    citizenship: str = Column(String, nullable=False)
    date_of_birth = Column(String, nullable=True)
    area_of_residence_id = Column(Integer, ForeignKey("area_of_residences.id"))
    last_attend = Column(String, nullable=True)
    occupation = Column(String, nullable=False)
    tribe = Column(String, nullable=False)
    residence_area = relationship("AreaOfResidenceModel", backref=None, lazy='joined')
