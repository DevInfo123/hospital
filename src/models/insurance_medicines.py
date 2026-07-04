from sqlalchemy import Column, Integer, ForeignKey, Date, Boolean, Float, String
from sqlalchemy.orm import relationship
from src.helpers.models import BaseModel


class InsuranceMedicineModel(BaseModel):
    __tablename__ = 'insurance_medicines'

    inventory_id = Column(Integer, ForeignKey('inventories.id'), nullable=False)
    insurance_id = Column(Integer, ForeignKey('insurances.id'), nullable=False)
    price = Column(Float, nullable=False)
    next_due_days = Column(Integer, nullable=True, default=0)
    max_quantity = Column(Integer, nullable=True, default=0)
    code = Column(String, nullable=True, default="")
    inventory = relationship("InventoryModel", backref=None, lazy='joined')

