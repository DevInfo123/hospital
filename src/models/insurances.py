from sqlalchemy import Column, String, Float, Boolean
from src.helpers.models import BaseModel


class InsuranceModel(BaseModel):
    __tablename__ = 'insurances'

    name: str = Column(String, nullable=False, unique=True, index=True)
    code: str = Column(String, nullable=False, unique=True)
    consultation_fee: float = Column(Float, nullable=False, default=0)
    description: str = Column(String, nullable=True)
    require_card_number: bool = Column(Boolean, nullable=True, default=False)
    require_reason: bool = Column(Boolean, nullable=True, default=False)
