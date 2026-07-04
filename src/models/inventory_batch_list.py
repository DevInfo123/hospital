from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import date

from src.helpers.models import BaseModel


class InventoryBatchListModel(BaseModel):
    __tablename__ = 'inventory_batch_list'

    inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    batch_id = Column(Integer, ForeignKey('inventory_batches.id'), nullable=False)
    expire_date = Column(String, nullable=True)
    quantity = Column(Integer, nullable=False)
    balance = Column(Integer, nullable=False)
    buying_price = Column(Float, nullable=False)
    selling_price = Column(Float, nullable=False)
    is_full_distributed = Column(Boolean, nullable=True, default=False)
    inventory = relationship("InventoryModel", backref=None, lazy='joined')
    inventory_batch = relationship("InventoryBatchModel", overlaps="batch_items")

    default_key = "inventory.name"
