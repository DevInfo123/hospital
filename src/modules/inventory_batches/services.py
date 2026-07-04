from src.models import InventoryBatchModel
from src.modules import ModuleBase
from src.modules.inventory_batches.inputs import InventoryBatchInput
from src.setup.database import async_session_scope
from sqlalchemy import select


class InventoryBatchService(ModuleBase[InventoryBatchModel, InventoryBatchInput, InventoryBatchInput]):
    @staticmethod
    async def get_number(batch_id: int):
        async with async_session_scope() as session:
            stmt = select(InventoryBatchModel.batch_number).filter(
                    InventoryBatchModel.id == batch_id,
                )
            result = await session.execute(stmt)
            results = result.scalars().all()
            return results[0] if results else None


InventoryBatchBase = InventoryBatchService(InventoryBatchModel)
