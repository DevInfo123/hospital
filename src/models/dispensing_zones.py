from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

from enum import Enum as PyEnum


class DispensingZoneType(PyEnum):
    PHARMACY = "pharmacy"
    LABORATORY = "laboratory"
    EMERGENCY = "emergency"
    CLINIC = "clinic"
    OPHTHALMOLOGY = "ophthalmology"


class DispensingZoneModel(BaseModel):
    __tablename__ = 'dispensing_zones'

    name: str = Column(String, nullable=False, index=True)
    inventory_type: str = Column(String, nullable=True)
    campus_guid: str = Column(String, nullable=False)
    campus_name: str = Column(String, nullable=True, default="MMC")
    # Define a composite unique constraint for campus_guid and inventory_id
    __table_args__ = (
        UniqueConstraint('campus_guid', 'name', name='uq_campus_dispensing_zone_name'),
    )
    default_key = "name"
