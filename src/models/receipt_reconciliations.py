from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.orm import relationship
from src.helpers.models import BaseModel


class ReceiptReconciliationModel(BaseModel):
    __tablename__ = 'receipt_reconciliations'

    number: str = Column(String, nullable=False, unique=True)
    amount: float = Column(Float, nullable=False)
    status: str = Column(String, nullable=False)
    reconciliation_date: str = Column(String, nullable=False)
    control_number: str = Column(String, nullable=True)
    document: str = Column(String, nullable=True)
    campus: str = Column(String, nullable=False)

    default_key = "number"
    chain_approval_name = "Hospital Receipt Reconciliation"
