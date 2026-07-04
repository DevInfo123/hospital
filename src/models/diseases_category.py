from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class DiseaseCategoryModel(BaseModel):
    __tablename__ = 'diseases_categories'

    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
