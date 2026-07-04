from typing import List

from sqlalchemy import select

from src.models.lab_test_inventories import LabTestInventoryModel
from src.modules import ModuleBase
from src.modules.lab_test_inventories.inputs import LabTestInventoryInput
from src.setup.database import async_session_scope


class LabTestInventoryService(ModuleBase[LabTestInventoryModel, LabTestInventoryInput, LabTestInventoryInput]):
    @staticmethod
    async def get_lab_test_inventory_guids(insurance_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(LabTestInventoryModel).filter(
                LabTestInventoryModel.id == insurance_id,
                LabTestInventoryModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            distributions = result.scalars().all()
            if not distributions:
                return []
            return [item.guid for item in distributions]


LabTestInventoryBase = LabTestInventoryService(LabTestInventoryModel)
