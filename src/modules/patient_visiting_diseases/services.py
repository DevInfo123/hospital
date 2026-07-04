from datetime import datetime
from typing import List

from sqlalchemy import select, func, case
from sqlalchemy.orm import aliased

from src.helpers.strawberry_input import ReportInput
from src.models import PatientVisitingDiseaseModel, PatientVisitingModel, PatientVisitingLabTestModel, \
    DiseaseModel
from src.modules import ModuleBase
from src.modules.patient_visiting_diseases.inputs import PatientVisitingDiseaseIn
from src.setup.database import async_session_scope


class PatientVisitingDiseaseService(
    ModuleBase[PatientVisitingDiseaseModel, PatientVisitingDiseaseIn, PatientVisitingDiseaseIn]):
    @staticmethod
    async def get_patient_visiting_disease_guids(visiting_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(PatientVisitingDiseaseModel).filter(
                PatientVisitingDiseaseModel.visiting_id == visiting_id,
                PatientVisitingDiseaseModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            batch_items = result.scalars().all()
            if not batch_items:
                return []
            return [item.disease.guid for item in batch_items]

    @staticmethod
    async def get_patient_visiting_disease_summary(inputs: ReportInput):
        async with async_session_scope() as session:
            # Aliases for clarity
            pv = aliased(PatientVisitingModel)
            pvltd = aliased(PatientVisitingDiseaseModel)  # Parent Table
            ds = aliased(DiseaseModel)
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            # Query
            stmt = (
                select(
                    ds.name.label("disease"),
                    func.count(case((pv.is_staff == True, 1))).label("staff"),
                    func.count(case((pv.is_student == True, 1))).label("student"),
                    func.count(case(((pv.is_staff == False) & (pv.is_student == False), 1))).label("others"),
                    func.count(pv.id).label("total"),
                )
                .select_from(pvltd)  # Explicitly define the base table
                .join(pv, pvltd.visiting_id == pv.id)  # Connect lab tests to patient visits
                .join(ds, pvltd.disease_id == ds.id)  # Connect disease model
                .where(
                    pvltd.created_at.between(inputs.start_date, inputs.end_date),
                    pvltd.is_deleted.is_(False),
                    pvltd.is_deleted.is_(False),
                )
            )

            if inputs.campus is not None:
                stmt = stmt.where(pv.campus_guid == inputs.campus)

            stmt = stmt.group_by(ds.name)
            result = await session.execute(stmt)
            records = result.all()

            final_results = []
            for record in records:
                disease, staff, student, others, total = record
                staff_pct = round((staff / total * 100) if total > 0 else 0, 2)
                student_pct = round((student / total * 100) if total > 0 else 0, 2)
                others_pct = round((others / total * 100) if total > 0 else 0, 2)

                final_results.append({
                    "disease": disease,
                    "staff": staff,
                    "student": student,
                    "others": others,
                    "total": total,
                    "staff_percentage": staff_pct,
                    "student_percentage": student_pct,
                    "others_percentage": others_pct,
                })

            return final_results


PatientVisitingDiseaseBase = PatientVisitingDiseaseService(PatientVisitingDiseaseModel)
