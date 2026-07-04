from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class CollegeModel(BaseModel):
    __tablename__ = 'colleges'

    name: str = Column(String, nullable=False)
    code: str = Column(String, nullable=False)
    campus_id: int = Column(Integer, ForeignKey('campuses.id'), nullable=False)
    description: str = Column(String, nullable=True)
    campus = relationship('CampusModel', backref=None, lazy='joined')

    default_key = "name"
