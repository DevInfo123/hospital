from datetime import datetime

from sqlalchemy import select
from src.models import PatientVisitingLabTestModel, PatientVisitingModel, LabTestModel
from src.modules import ModuleBase
from src.modules.patent_visiting_lab_tests.inputs import PatientVisitingLabTestInput
from src.setup.database import async_session_scope


class PatientVisitingLabTestService(
    ModuleBase[PatientVisitingLabTestModel, PatientVisitingLabTestInput, PatientVisitingLabTestInput]):
    @staticmethod
    async def check_pending_visiting_lab_tests(visiting_id: int, group_id: int, rch_usage: bool = False):
        async with (async_session_scope() as session):
            stmt = select(PatientVisitingLabTestModel.guid).join(LabTestModel,
                  LabTestModel.id == PatientVisitingLabTestModel.lab_test_id).filter(
                PatientVisitingLabTestModel.visiting_id == visiting_id,
                LabTestModel.group_id == group_id,
                PatientVisitingLabTestModel.status.is_(False),
                PatientVisitingLabTestModel.rch_usage.is_(rch_usage),
                PatientVisitingLabTestModel.is_deleted.is_(False))
            ex = await session.execute(stmt)
            result = ex.scalars().all()
            return True if result else False

    @staticmethod
    async def check_patient_lab_test_within(date: str, visiting: PatientVisitingModel, lab_test_id: int):
        async with async_session_scope() as session:
            end_date = datetime.now()
            start_date = datetime.strptime(date, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0)
            stmt = (
                select(PatientVisitingLabTestModel)
                .join(PatientVisitingModel,
                      PatientVisitingModel.id == PatientVisitingLabTestModel.visiting_id)  # Adjust FK accordingly
                .where(
                    PatientVisitingLabTestModel.created_at.between(start_date, end_date),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingLabTestModel.is_deleted.is_(False),
                    PatientVisitingModel.patient_id == visiting.patient_id,
                    PatientVisitingLabTestModel.lab_test_id == lab_test_id,
                    PatientVisitingModel.insurance_id == visiting.insurance_id
                )
            )
            stmt = stmt.order_by(PatientVisitingLabTestModel.created_at.desc())
            result = await session.execute(stmt)
            results = result.all()  # Extract first element from each tuple
            if len(results) > 0:
                results = [row[0] for row in results]  # Extract first element from each tuple
                return results[0]
            return None


PatientVisitingLabTestBase = PatientVisitingLabTestService(PatientVisitingLabTestModel)
