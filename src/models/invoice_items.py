from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InvoiceItemsModel(BaseModel):
    __tablename__ = 'invoice_items'

    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    discount = Column(Float, nullable=True, default=0)
    insurance_coverage = Column(Float, nullable=True, default=0)
    total_amount = Column(Float, nullable=False)
    invoice = relationship("InvoiceModel", overlaps="invoice_items")
    reference = Column(String, nullable=True)

    default_key = "name"
