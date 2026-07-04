from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InventoryOrderModel(BaseModel):
    __tablename__ = 'inventory_orders'

    dispensing_zone_id = Column(Integer, ForeignKey('dispensing_zones.id'), nullable=False)
    status = Column(String, nullable=False)
    number = Column(String, nullable=False, unique=True)
    order_items = relationship(
        "InventoryOrderListModel",
        lazy='subquery',
        back_populates="inventory_order",
        primaryjoin="and_(InventoryOrderModel.id == InventoryOrderListModel.inventory_order_id, "
                    "InventoryOrderListModel.is_deleted == False)"
    )
    dispensing_zone = relationship("DispensingZoneModel", backref=None, lazy='joined')

    default_key = "number"
    chain_approval_name = "Hospital Inventory Orders"
