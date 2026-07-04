from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class BulkMailModel(BaseModel):
    __tablename__ = 'bulk_mails'

    name = Column(String, nullable=False)
    code = Column(String, nullable=False, index=True)
    mails = Column(String, nullable=False)


