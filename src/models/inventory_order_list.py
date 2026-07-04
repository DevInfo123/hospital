from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import date

from src.helpers.models import BaseModel


class InventoryOrderListModel(BaseModel):
    __tablename__ = 'inventory_order_list'

    inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    inventory_order_id = Column(Integer, ForeignKey('inventory_orders.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    full_allocated = Column(Boolean, nullable=True, default=False)
    quantity_provided = Column(Integer, nullable=False, default=0)
    inventory = relationship("InventoryModel", backref=None, lazy='joined')
    inventory_order = relationship("InventoryOrderModel", overlaps="order_items")

    default_key = "inventory.name"
