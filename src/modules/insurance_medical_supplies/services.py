from typing import List

from sqlalchemy import select

from src.models.insurance_medical_supplies import InsuranceMedicalSupplyModel
from src.modules import ModuleBase
from src.modules.insurance_medical_supplies.inputs import InsuranceMedicalSupplyInput
from src.setup.database import async_session_scope


class InsuranceMedicalSupplyService(ModuleBase[InsuranceMedicalSupplyModel, InsuranceMedicalSupplyInput, InsuranceMedicalSupplyInput]):
    @staticmethod
    async def get_insurance_material_supply_guids(insurance_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(InsuranceMedicalSupplyModel).filter(
                InsuranceMedicalSupplyModel.id == insurance_id,
                InsuranceMedicalSupplyModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            items = result.scalars().all()
            if not items:
                return []
            return [item.guid for item in items]


InsuranceMedicalSupplyBase = InsuranceMedicalSupplyService(InsuranceMedicalSupplyModel)
