from sqlalchemy import Column, Integer, ForeignKey, Date, Boolean, Float, String
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class LabTestModel(BaseModel):
    __tablename__ = 'laboratory_tests'

    group_id = Column(Integer, ForeignKey('laboratory_test_groups.id'), nullable=False)
    name: str = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    description: str = Column(String, nullable=True)
    is_blood_test: bool = Column(Boolean, nullable=True, default=False)
    require_high_blood: bool = Column(Boolean, nullable=True, default=False)
    rch_usage: bool = Column(Boolean, nullable=True, default=False)
    campus_guid: str = Column(String, nullable=True)
    group = relationship("LabTestGroupModel", backref=None, lazy='joined')

