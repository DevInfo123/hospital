from datetime import datetime
from typing import List

from sqlalchemy import select, func, case
from sqlalchemy.orm import aliased

from src.models import PatientVisitingProvisionalDiagnosisModel
from src.modules import ModuleBase
from src.modules.patient_visiting_provisional_diagnosis.inputs import PatientVisitingProvisionalDiagnosisIn
from src.setup.database import async_session_scope


class PatientVisitingProvisionalDiagnosisService(
    ModuleBase[PatientVisitingProvisionalDiagnosisModel, PatientVisitingProvisionalDiagnosisIn, PatientVisitingProvisionalDiagnosisIn]):
    @staticmethod
    async def get_patient_visiting_provisional_diagnosis_guids(visiting_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(PatientVisitingProvisionalDiagnosisModel).filter(
                PatientVisitingProvisionalDiagnosisModel.visiting_id == visiting_id,
                PatientVisitingProvisionalDiagnosisModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            results = result.scalars().all()
            if not results:
                return []
            return [item.disease.guid for item in results]



PatientVisitingProvisionalDiagnosisBase = PatientVisitingProvisionalDiagnosisService(PatientVisitingProvisionalDiagnosisModel)
