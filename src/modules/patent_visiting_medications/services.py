from datetime import datetime

from sqlalchemy import select

from src.models import PatientVisitingMedicationModel, PatientVisitingModel
from src.modules import ModuleBase
from src.modules.inventories.services import InventoryBase
from src.modules.patent_visiting_medications.inputs import PatientVisitingMedicationInput
from src.setup.database import async_session_scope


class PatientVisitingMedicationService(
    ModuleBase[PatientVisitingMedicationModel, PatientVisitingMedicationInput, PatientVisitingMedicationInput]):
    @staticmethod
    async def check_pending_visiting_medications(visiting_id: int):
        async with async_session_scope() as session:
            stmt = select(PatientVisitingMedicationModel.guid).filter(
                PatientVisitingMedicationModel.visiting_id == visiting_id,
                PatientVisitingMedicationModel.status.is_(False),
                PatientVisitingMedicationModel.is_deleted.is_(False))
            ex = await session.execute(stmt)
            result = ex.scalars().all()
            return True if result else False

    @staticmethod
    async def check_patient_medication_within(date: str, visiting: PatientVisitingModel, medication_id: int):
        async with async_session_scope() as session:
            end_date = datetime.now()
            start_date = datetime.strptime(date, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0)
            stmt = (
                select(PatientVisitingMedicationModel)
                .join(PatientVisitingModel,
                      PatientVisitingModel.id == PatientVisitingMedicationModel.visiting_id)  # Adjust FK accordingly
                .where(
                    PatientVisitingMedicationModel.created_at.between(start_date, end_date),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingMedicationModel.is_deleted.is_(False),
                    PatientVisitingModel.patient_id == visiting.patient_id,
                    PatientVisitingMedicationModel.inventory_id == medication_id,
                    PatientVisitingModel.insurance_id == visiting.insurance_id
                )
            )
            stmt = stmt.order_by(PatientVisitingMedicationModel.created_at.desc())
            result = await session.execute(stmt)
            results = result.all()  # Extract first element from each tuple
            if len(results) > 0:
                results = [row[0] for row in results]  # Extract first element from each tuple
                return results[0]
            return None

    @staticmethod
    async def update_is_paid_medication(vising_id, reference, info):
       inventory = await InventoryBase.get(reference)
       if inventory:
           medication = await PatientVisitingMedicationBase.is_exist({'inventory_id': inventory.id, 'visiting_id': vising_id, 'is_paid': False})
           if medication:
               await PatientVisitingMedicationBase.update(medication, {'is_paid': True}, info)

PatientVisitingMedicationBase = PatientVisitingMedicationService(PatientVisitingMedicationModel)
