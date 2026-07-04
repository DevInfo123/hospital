from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class ProcedureModel(BaseModel):
    __tablename__ = 'patient_visiting_procedures'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"), index=True)
    medical_supply_id = Column(Integer, ForeignKey("medical_supplies.id"), index=True)
    medical_supply = relationship("MedicalSupplyModel", backref=None, lazy='joined')


    # reports = relationship(
    #     "ProcedureReportModel",
    #     lazy='subquery',
    #     back_populates="procedure",
    #     primaryjoin="and_(ProcedureModel.id == ProcedureReportModel.procedure_id), "
    #                 "ProcedureReportModel.is_deleted == False)"
    # )
