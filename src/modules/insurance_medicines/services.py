from typing import List

from sqlalchemy import select

from src.models import InsuranceMedicineModel
from src.modules import ModuleBase
from src.modules.insurance_medicines.inputs import InsuranceMedicineInput
from src.setup.database import async_session_scope


class InsuranceMedicineService(ModuleBase[InsuranceMedicineModel, InsuranceMedicineInput, InsuranceMedicineInput]):
    @staticmethod
    async def get_insurance_medicine_guids(insurance_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(InsuranceMedicineModel).filter(
                InsuranceMedicineModel.id == insurance_id,
                InsuranceMedicineModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            distributions = result.scalars().all()
            if not distributions:
                return []
            return [item.guid for item in distributions]


InsuranceMedicineBase = InsuranceMedicineService(InsuranceMedicineModel)
