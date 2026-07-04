from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class DepartmentModel(BaseModel):
    __tablename__ = 'departments'

    name: str = Column(String, nullable=False)
    code: str = Column(String, nullable=False)
    college_id: int = Column(Integer, ForeignKey('colleges.id'), nullable=False)
    description: str = Column(String, nullable=True)
    college = relationship('CollegeModel', backref=None, lazy='joined')

    default_key = 'name'
