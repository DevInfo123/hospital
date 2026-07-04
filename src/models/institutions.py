from sqlalchemy import Column, String
from src.helpers.models import BaseModel


class InstitutionModel(BaseModel):
    __tablename__ = 'institutions'

    name = Column(String, nullable=False)  
    code = Column(String, nullable=False)  
    address = Column(String, nullable=True) 
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
