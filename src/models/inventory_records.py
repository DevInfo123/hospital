from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InventoryRecordModel(BaseModel):
    __tablename__ = 'inventory_records'

    inventory_id = Column(Integer, ForeignKey("inventories.id"))
    description = Column(String, nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    balance = Column(Integer, nullable=True, default=0)
    campus_guid = Column(String, nullable=True, default=None)
    reference = Column(String, nullable=True, default="-")
    dispensing_id = Column(Integer, nullable=True, default=None)
    type = Column(String(1), nullable=True, index=True) # D-Dispensed, R-Receive, A-Adjustment, T-Transfer

    # Define the relationship with the UnitModel
    inventory = relationship("InventoryModel", backref=None, lazy='joined')
