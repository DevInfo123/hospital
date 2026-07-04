from sqlalchemy import Column, String, Float, Boolean
from src.helpers.models import BaseModel


class MedicalSupplyModel(BaseModel):
    __tablename__ = 'medical_supplies'

    name: str = Column(String, nullable=False, index=True)
    code: str = Column(String, nullable=False, index=True)
    fee: float = Column(Float, nullable=False, default=0)
    file_to: str = Column(String, nullable=False)

