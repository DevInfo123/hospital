
from sqlalchemy import func, select

from src.models import StoreDistributionModel, InventoryBatchListModel, InventoryBatchModel, InventoryModel
from src.modules import ModuleBase
from src.modules.store_distributions.inputs import StoreDistributionInput
from src.setup.database import async_session_scope


class StoreDistributionService(ModuleBase[StoreDistributionModel, StoreDistributionInput, StoreDistributionInput]):
    @staticmethod
    async def get_inventory_batch_item_by_inventory_name(name: str):
        try:
            async with async_session_scope() as session:
                stmt = select(InventoryBatchListModel).join(
                    InventoryBatchModel,  # Join with InventoryBatchModel
                    InventoryBatchListModel.batch_id == InventoryBatchModel.id  # Join condition
                ).join(
                    InventoryModel,  # Join with InventoryModel
                    InventoryBatchListModel.inventory_id == InventoryModel.id  # Join condition
                ).filter(
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryModel.is_deleted.is_(False),
                    InventoryBatchModel.status == 'Approved',
                    func.lower(InventoryModel.name) == name.lower(),  # Case-insensitive exact match
                    InventoryBatchListModel.is_full_distributed.is_(False)
                ).order_by(InventoryBatchListModel.id.asc())

                # Execute the query
                result = await session.execute(stmt)
                # Fetch the results
                results = result.scalars().all()  # Use scalars() to get results directly
                if results:
                    return results[0]
        except Exception as e:
            print(e)
        return None




StoreDistributionBase = StoreDistributionService(StoreDistributionModel)
