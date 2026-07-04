from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class FamilyPlaningMethodologyModel(BaseModel):
    __tablename__ = 'family_planing_methodologies'

    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    description = Column(String, nullable=True)
