from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class StoreDistributionModel(BaseModel):
    __tablename__ = 'store_distributions'

    campus_guid = Column(String, nullable=False)
    status = Column(String, nullable=False)
    number = Column(String, nullable=False, unique=True)
    distribution_items = relationship(
        "StoreDistributionListModel",
        lazy='subquery',
        back_populates="store_distribution",
        primaryjoin="and_(StoreDistributionModel.id == StoreDistributionListModel.distribution_id, "
                    "StoreDistributionListModel.is_deleted == False)"
    )
    default_key = "number"
    chain_approval_name = "Store Distribution"
