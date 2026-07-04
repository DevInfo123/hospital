from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import date

from src.helpers.models import BaseModel


class StoreDistributionListModel(BaseModel):
    __tablename__ = 'store_distribution_list'

    distribution_id = Column(Integer, ForeignKey('store_distributions.id'), nullable=False)
    batch_list_id = Column(Integer, ForeignKey('inventory_batch_list.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    balance = Column(Integer, nullable=False)
    selling_price = Column(Float, nullable=False)
    batch_list = relationship("InventoryBatchListModel", backref=None, lazy='joined')
    store_distribution = relationship("StoreDistributionModel", overlaps="distribution_items")

