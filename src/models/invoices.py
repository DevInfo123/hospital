from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InvoiceModel(BaseModel):
    __tablename__ = 'invoices'

    name: str = Column(String, nullable=True)
    patient_visiting_id: int = Column(Integer, ForeignKey('patient_visiting.id'), nullable=False)
    number: str = Column(String, nullable=False, unique=True)
    amount: float = Column(Float, nullable=False)
    amount_paid: float = Column(Float, nullable=False, default=0)
    discount = Column(Float, nullable=True, default=0)
    insurance_coverage: float = Column(Float, nullable=True, default=0)
    is_full_paid: bool = Column(Boolean, nullable=False, default=False)
    file_to: str = Column(String, nullable=False)
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')
    invoice_items = relationship(
        "InvoiceItemsModel",
        lazy='subquery',
        back_populates="invoice",
        primaryjoin="and_(InvoiceModel.id == InvoiceItemsModel.invoice_id, "
                    "InvoiceItemsModel.is_deleted == False)"
    )

    default_key = "number"
