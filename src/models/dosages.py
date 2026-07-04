from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class DosageModel(BaseModel):
    __tablename__ = 'dosages'

    name = Column(String, nullable=False)  # e.g., "1X2/7" or "10 mg/kg"
    quantity = Column(Integer, nullable=False)  # Total quantity prescribed (tablets or mL)
    instructions = Column(Text, nullable=True)  # Extra instructions
