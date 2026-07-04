from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class ReceiptReconciliationItemModel(BaseModel):
    __tablename__ = 'receipt_reconciliation_items'

    receipt_reconciliation_id = Column(Integer, ForeignKey('receipt_reconciliations.id'), nullable=False)
    receipt_id = Column(Integer, ForeignKey('receipts.id'), nullable=False)
    receipt = relationship("ReceiptModel", backref=None, lazy='joined')

