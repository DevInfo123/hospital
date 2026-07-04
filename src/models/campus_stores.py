from sqlalchemy import Column, String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class CampusStoreModel(BaseModel):
    __tablename__ = 'campus_stores'

    campus_guid = Column(String, nullable=False, index=True)
    inventory_id = Column(Integer, ForeignKey("inventories.id"))
    balance = Column(Integer, nullable=False)

    # Define a composite unique constraint for campus_guid and inventory_id
    # __table_args__ = (
    #     UniqueConstraint('campus_guid', 'inventory_id', name='uq_campus_inventory'),
    # )

    inventory = relationship("InventoryModel", backref=None, lazy='joined')

