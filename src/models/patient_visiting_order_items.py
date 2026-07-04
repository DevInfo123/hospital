from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingOrderItemsModel(BaseModel):
    __tablename__ = 'patient_visiting_order_items'

    order_id = Column(Integer, ForeignKey('patient_visiting_orders.id'), nullable=False)
    name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    discount = Column(Float, nullable=True, default=0)
    insurance_cover = Column(Float, nullable=True, default=0)
    total_amount = Column(Float, nullable=False)
    order = relationship("PatientVisitingOrderModel", overlaps="order_items")
    reference = Column(String, nullable=True)

    default_key = "name"
