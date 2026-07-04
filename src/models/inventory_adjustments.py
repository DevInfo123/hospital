from sqlalchemy import Column, String, Integer, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InventoryAdjustmentModel(BaseModel):
    __tablename__ = 'inventory_adjustments'

    number: str = Column(String, nullable=False, index=True)
    request_from = Column(String, nullable=False)
    inventory_id = Column(Integer, ForeignKey("inventories.id"))
    remark = Column(String, nullable=False)
    status = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    balance = Column(Integer, nullable=True, default=0)
    campus_guid = Column(String, nullable=True, default=None)
    campus_store_id = Column(Integer, nullable=True, default=None)
    dispensing_zone_id = Column(Integer, nullable=True, default=None)

    # Define the relationship with the UnitModel
    inventory = relationship("InventoryModel", backref=None, lazy='joined')

    default_key = "number"
    chain_approval_name = "Inventory Adjustments"