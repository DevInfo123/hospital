from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class UserRoleModel(BaseModel):
    __tablename__ = 'user_roles'

    role_id: int = Column(Integer, ForeignKey("roles.id"), nullable=False)
    role = relationship('RoleModel', backref=None, lazy='joined')
    user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)
    # Needed by UserRoleMutation.remove_role_to_user (`check_guid.user.guid`) -
    # the original code called this relationship without it being defined.
    user = relationship('UserModel', lazy='joined')
