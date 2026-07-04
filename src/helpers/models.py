import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel as PydanticBaseModel
from sqlalchemy import Column, DateTime, String, Boolean, Integer
from sqlalchemy.ext.declarative import as_declarative

from src.setup.database import metadata


class UserInfoModel(PydanticBaseModel):
    id: Optional[int] = None
    guid: Optional[UUID] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    user_type: Optional[str] = None
    department: Optional[str] = None
    salutation: Optional[str] = None
    campus: Optional[str] = None
    authorities: Optional[List[str]] = None


class NameCodeServiceInput(PydanticBaseModel):
    guid: str = None
    name: str
    code: str
    service: str
    description: str = None


@dataclass
class Permission(object):
    name: str


@as_declarative(metadata=metadata)
class BaseModel:
    """
    Shared SQLAlchemy declarative base for every model across all domains
    (identity/HR, hospital operations, workflow/audit). Bound to the single
    `metadata` object from src.setup.database so Alembic autogenerate sees
    the full merged schema in one place.
    """
    __abstract__ = True
    id = Column(Integer, primary_key=True, index=True)
    guid = Column(String, default=lambda: str(uuid.uuid4()), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    created_by = Column(Integer, nullable=True, index=True)
    updated_by = Column(Integer, nullable=True, index=True)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(Boolean, default=False)
    deleted_by = Column(Integer, nullable=True, index=True)


# Every module's ModuleBase[ModelType, ...] generic bound used this name for
# its TypeVar bound. It used to point at a second, disconnected declarative
# base (`declarative_base()`) that no real model ever inherited from - an
# alias to the real base is both a fix and a simplification.
Base = BaseModel
