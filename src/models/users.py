from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel

STR_LEN: int = 255


class UserModel(BaseModel):
    __tablename__ = 'users'

    username: str = Column(String, unique=True, nullable=False)
    first_name: str = Column(String, nullable=False)
    middle_name: str = Column(String, nullable=True)
    last_name: str = Column(String, nullable=False)
    email: str = Column(String, nullable=False)
    password = Column(String(STR_LEN), nullable=False)
    phone_number: str = Column(String, nullable=True)
    gender: str = Column(String, nullable=False)
    physical_address: str = Column(String, nullable=True)
    postal_address: str = Column(String, nullable=True)
    place_of_birth: str = Column(String, nullable=True)
    date_of_birth = Column(String, nullable=True)
    nin: str = Column(String, nullable=True)
    user_type: str = Column(String, nullable=True)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    photo: str = Column(String, nullable=True)
    signature: str = Column(String, nullable=True)
    is_verified = Column(Boolean, default=False)
    country_id: int = Column(Integer, ForeignKey('countries.id'), nullable=True)
    salutation_id: int = Column(Integer, ForeignKey('salutations.id'), nullable=True)
    marital_status_id: int = Column(Integer, ForeignKey('marital_statuses.id'), nullable=True)
    country = relationship('CountryModel', lazy='subquery')
    staff = relationship("StaffModel", uselist=False, lazy='subquery', back_populates="user")
    salutation = relationship('SalutationModel', lazy='subquery')
    marital_status = relationship('MaritalStatusModel', lazy='subquery')

    default_key = 'username'
