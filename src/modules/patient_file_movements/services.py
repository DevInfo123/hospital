from datetime import datetime
from typing import List

from sqlalchemy import select

from src.helpers.strawberry_input import ReportInput
from src.models import PatientFileMovementModel
from src.modules import ModuleBase
from src.modules.patient_file_movements.inputs import PatientFileMovementIn
from src.setup.database import async_session_scope


class PatientFileMovementService(ModuleBase[PatientFileMovementModel, PatientFileMovementIn, PatientFileMovementIn]):
    pass

    @staticmethod
    async def hospital_day_night_visiting_summary_schedule(inputs: ReportInput):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            # Query
            stmt = select(PatientFileMovementModel).where(
                PatientFileMovementModel.created_at.between(inputs.start_date, inputs.end_date),
                PatientFileMovementModel.is_deleted.is_(False),
                PatientFileMovementModel.campus_reference == inputs.campus,
                PatientFileMovementModel.file_from == 'Reception'
            ).order_by(PatientFileMovementModel.created_at.desc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

PatientFileMovementBase = PatientFileMovementService(PatientFileMovementModel)
