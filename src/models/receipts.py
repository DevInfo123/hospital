from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class ReceiptModel(BaseModel):
    __tablename__ = 'receipts'

    # name: str = Column(String, nullable=False)
    invoice_id: int = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    number: str = Column(String, nullable=False, unique=True)
    amount: float = Column(Float, nullable=False)
    recon_status: bool = Column(Boolean, nullable=False, default=False)
    invoice = relationship("InvoiceModel", backref=None, lazy='joined')
    campus: str = Column(String, nullable=True)

    default_key = "number"
