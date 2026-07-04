from sqlalchemy import Column, String, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingMedicationModel(BaseModel):
    __tablename__ = 'patient_visiting_medications'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"))
    inventory_id = Column(Integer, ForeignKey("inventories.id"))
    dosage_id = Column(Integer, ForeignKey("dosages.id"))
    status = Column(Boolean, nullable=False, default=False)
    campus_reference = Column(String, nullable=True)
    quantity = Column(Integer, nullable=True, default=0)
    balance_dispensed = Column(Integer, nullable=True, default=0)
    is_paid = Column(Boolean, nullable=True, default=False)
    medicine = relationship("InventoryModel", backref=None, lazy='joined')
    visiting = relationship("PatientVisitingModel", backref=None, lazy='joined')
    dosage = relationship("DosageModel", backref=None, lazy='joined')


