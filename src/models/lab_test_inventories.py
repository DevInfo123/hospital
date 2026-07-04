from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class LabTestInventoryModel(BaseModel):
    __tablename__ = 'laboratory_test_inventories'

    lab_test_id = Column(Integer, ForeignKey('laboratory_tests.id'), nullable=False)
    inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    inventory = relationship("InventoryModel", backref=None, lazy='joined')

