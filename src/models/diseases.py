from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class DiseaseModel(BaseModel):
    __tablename__ = 'diseases'

    name = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey("diseases_categories.id"), nullable=True)
    short_name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    category = relationship("DiseaseCategoryModel", backref=None, lazy='joined')
