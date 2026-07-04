from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class LabTestInventoryWithSameUsageModel(BaseModel):
    __tablename__ = 'laboratory_test_inventor_with_same_usage'

    priority_inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    same_inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)

    priority_inventory = relationship(
        "InventoryModel",
        foreign_keys=[priority_inventory_id],
        backref=None,
        lazy='joined'
    )
    same_inventory = relationship(
        "InventoryModel",
        foreign_keys=[same_inventory_id],
        backref=None,
        lazy='joined'
    )
