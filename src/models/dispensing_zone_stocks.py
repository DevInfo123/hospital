from sqlalchemy import Column, String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class DispensingZoneStockModel(BaseModel):
    __tablename__ = 'dispensing_zone_stocks'

    dispensing_zone_id = Column(Integer, ForeignKey("dispensing_zones.id"))
    inventory_id = Column(Integer, ForeignKey("inventories.id"))
    balance = Column(Integer, nullable=False)
    min_balance = Column(Integer, nullable=True, default=0)

    # Define a composite unique constraint for campus_guid and inventory_id
    # __table_args__ = (
    #     UniqueConstraint('campus_guid', 'inventory_id', name='uq_campus_inventory'),
    # )

    inventory = relationship("InventoryModel", backref=None, lazy='joined')

