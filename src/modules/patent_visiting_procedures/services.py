from src.models import ProcedureModel, ProcedureReportModel
from src.modules import ModuleBase
from src.modules.patent_visiting_procedures.inputs import PatientVisitingProcedureInput


class PatientVisitingProcedureService(
    ModuleBase[ProcedureModel, PatientVisitingProcedureInput, PatientVisitingProcedureInput]):
    pass



PatientVisitingProcedureBase = PatientVisitingProcedureService(ProcedureModel)
PatientVisitingProcedureReportBase = PatientVisitingProcedureService(ProcedureReportModel)