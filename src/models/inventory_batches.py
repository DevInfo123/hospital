from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class InventoryBatchModel(BaseModel):
    __tablename__ = 'inventory_batches'

    batch_number = Column(String, nullable=False, unique=True, index=True)
    received_date = Column(String, nullable=True)
    provider = Column(String, nullable=True)
    status = Column(String, nullable=False)
    batch_items = relationship(
        "InventoryBatchListModel",
        lazy='subquery',
        back_populates="inventory_batch",
        primaryjoin="and_(InventoryBatchModel.id == InventoryBatchListModel.batch_id, "
                    "InventoryBatchListModel.is_deleted == False)"
    )
    default_key = "batch_number"
    chain_approval_name = "Receive Inventory Batch"
