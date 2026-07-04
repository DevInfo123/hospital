from sqlalchemy import Column, String, Date, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingOrderModel(BaseModel):
    __tablename__ = 'patient_visiting_orders'

    name: str = Column(String, nullable=True)
    patient_visiting_id: int = Column(Integer, ForeignKey('patient_visiting.id'), nullable=False)
    number: str = Column(String, nullable=False, unique=True)
    amount: float = Column(Float, nullable=False)
    discount = Column(Float, nullable=True, default=0)
    insurance_coverage: float = Column(Float, nullable=True, default=0)
    file_to: str = Column(String, nullable=False)
    is_received: bool = Column(Boolean, nullable=True, default=False)
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')
    card_number: str = Column(String, nullable=True)
    order_items = relationship(
        "PatientVisitingOrderItemsModel",
        lazy='subquery',
        back_populates="order",
        primaryjoin="and_(PatientVisitingOrderModel.id == PatientVisitingOrderItemsModel.order_id, "
                    "PatientVisitingOrderItemsModel.is_deleted == False)"
    )

    default_key = "number"