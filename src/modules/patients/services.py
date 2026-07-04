from typing import Optional

from src.models import PatientModel
from src.modules import ModuleBase
from src.modules.patients.input import PatientInput
from sqlalchemy import select

from src.setup.database import async_session_scope


class PatientService(ModuleBase[PatientModel, PatientInput, PatientInput]):
    pass

    async def get_with_greatest_id(self) -> Optional[PatientModel]:
        """Get patient with the greatest ID."""
        async with async_session_scope() as session:
            stmt = select(self.model).order_by(self.model.id.desc()).limit(1)
            result = await session.execute(stmt)
            return result.scalars().first()

PatientBase = PatientService(PatientModel)
