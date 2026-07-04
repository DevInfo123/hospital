from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class MedicationMaterialModel(BaseModel):
    __tablename__ = 'medication_materials'

    inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    material_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    inventory = relationship("InventoryModel", backref=None, lazy='joined')

    material = relationship(
        "InventoryModel",
        foreign_keys=[material_id],
        backref=None,
        lazy='joined'
    )
    inventory = relationship(
        "InventoryModel",
        foreign_keys=[inventory_id],
        backref=None,
        lazy='joined'
    )

