from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class ChildGrowthRateModel(BaseModel):
    __tablename__ = 'child_growth_rates'

    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
