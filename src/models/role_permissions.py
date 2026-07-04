from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class RolePermissionModel(BaseModel):
    __tablename__ = 'role_permissions'

    role_id: int = Column(Integer, ForeignKey("roles.id"), nullable=False)
    role = relationship('RoleModel', backref=None, lazy='joined')
    permission_id: int = Column(Integer, ForeignKey("permissions.id"), nullable=False)
    permission = relationship('PermissionModel', backref=None, lazy='joined')
