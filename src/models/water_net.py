from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class WaterNetModel(BaseModel):
    __tablename__ = 'water_nets'

    title = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    country = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)
    participant_number = Column(String, nullable=False)
