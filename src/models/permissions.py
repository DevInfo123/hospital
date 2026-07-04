from sqlalchemy import Column, String

from src.helpers.models import BaseModel


class PermissionModel(BaseModel):
    __tablename__ = 'permissions'

    name: str = Column(String, nullable=False, unique=True)
    code: str = Column(String, nullable=False, unique=True)
    description: str = Column(String, nullable=True)
    service: str = Column(String, nullable=True)
