from enum import Enum as PyEnum

from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Enum, Text, Float
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

from src.helpers.models import BaseModel


# Define Enum for Item Types
class InventoryType(PyEnum):
    MEDICINE = "Medicine"
    SUPPLY = "Supply"
    MATERIAL = "Material"


class InventoryModel(BaseModel):
    __tablename__ = 'inventories'

    name = Column(String, nullable=False, index=True)
    measure_unit_id = Column(Integer, ForeignKey("measure_units.id"))
    min_quantity = Column(Integer, nullable=True)
    balance = Column(Integer, nullable=True, default=0)
    price = Column(Float, nullable=True, default=0)
    type = Column(String, nullable=False)  # Correct usage of Enum
    is_expired = Column(Boolean, default=False, nullable=False)
    require_material = Column(Boolean, default=False, nullable=True)
    is_reusable = Column(Boolean, default=False, nullable=True)
    description = Column(Text, nullable=True)  # not indexed: MySQL needs a key-length prefix to index TEXT columns
    used_once = Column(Boolean, nullable=True, default=False)

    # Define the relationship with the UnitModel
    measure_unit = relationship("MeasureUnitModel", backref=None, lazy='joined')

    default_key = "name"
