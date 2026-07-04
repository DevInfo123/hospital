from typing import List

from sqlalchemy import select

from src.models import InventoryBatchListModel, InventoryBatchModel
from src.modules import ModuleBase
from src.modules.inventory_batch_list.inputs import InventoryBatchListInput
from src.setup.database import async_session_scope


class InventoryBatchListService(ModuleBase[InventoryBatchListModel, InventoryBatchListInput, InventoryBatchListInput]):
    @staticmethod
    async def get_batch_item_guids(item_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(InventoryBatchListModel).filter(
                InventoryBatchListModel.batch_id == item_id,
                InventoryBatchListModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            batch_items = result.scalars().all()
            if not batch_items:
                return []
            return [item.guid for item in batch_items]

    @staticmethod
    async def remained_inventory_batch_list(inventory_id: int):
        async with async_session_scope() as session:
            stmt = (
                select(InventoryBatchListModel)
                .join(InventoryBatchModel,
                      InventoryBatchModel.id == InventoryBatchListModel.batch_id)
                .filter(
                    InventoryBatchModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    InventoryBatchModel.status == 'Approved',
                    InventoryBatchListModel.balance > 0
                )
                .order_by(InventoryBatchListModel.id.asc())
            )
            result = await session.execute(stmt)
            return result.scalars().all()

    @staticmethod
    async def get_inventory_price(inventory_id: int):
        async with async_session_scope() as session:
            stmt = (
                select(InventoryBatchListModel)
                .join(InventoryBatchModel,
                      InventoryBatchModel.id == InventoryBatchListModel.batch_id)
                .filter(
                    InventoryBatchModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    InventoryBatchModel.status == 'Approved',
                )
                .order_by(InventoryBatchListModel.id.desc()).limit(1)
            )
            result = await session.execute(stmt)
            results = result.scalars().all()
            return results[0].selling_price if results else None


    @staticmethod
    async def get_un_distributed_inventory_batches(inventory_id: int):
        async with async_session_scope() as session:
            stmt = (
                select(InventoryBatchListModel)
                .join(InventoryBatchModel,
                      InventoryBatchModel.id == InventoryBatchListModel.batch_id)
                .filter(
                    InventoryBatchModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    InventoryBatchModel.status == 'Approved',
                    InventoryBatchListModel.is_full_distributed.is_(False),
                )
                .order_by(InventoryBatchListModel.id.desc())
            )
            result = await session.execute(stmt)
            return result.scalars().all()

InventoryBatchListBase = InventoryBatchListService(InventoryBatchListModel)
