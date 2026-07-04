from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InventoryOrderDistributionModel(BaseModel):
    __tablename__ = 'inventory_order_distributions'

    order_item_id: int = Column(Integer, ForeignKey('inventory_order_list.id'), nullable=False)
    distribution_item_id: int = Column(Integer, ForeignKey('store_distribution_list.id'), nullable=False)
    balance: int = Column(Integer, nullable=False)
    order_item = relationship("InventoryOrderListModel", overlaps="order_item_distribution", lazy='joined')
    distribution_item = relationship("StoreDistributionListModel", backref=None, lazy='joined')
