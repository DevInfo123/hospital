from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class ProcedureReportModel(BaseModel):
    __tablename__ = 'patient_visiting_procedure_reports'

    procedure_id: int = Column(Integer, ForeignKey("patient_visiting_procedures.id"), index=True)
    remark = Column(Text, nullable=True)


    # procedure = relationship("ProcedureModel", overlaps="reports")