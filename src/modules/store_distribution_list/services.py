from typing import List

from sqlalchemy import select, func

from src.models import StoreDistributionListModel, StoreDistributionModel, InventoryBatchListModel
from src.modules import ModuleBase
from src.modules.store_distribution_list.inputs import StoreDistributionListInput
from src.setup.database import async_session_scope


class StoreDistributionListService(
    ModuleBase[StoreDistributionListModel, StoreDistributionListInput, StoreDistributionListInput]):
    @staticmethod
    async def get_store_distribution_guids(distribution_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(StoreDistributionListModel).filter(
                StoreDistributionListModel.distribution_id == distribution_id,
                StoreDistributionListModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            distributions = result.scalars().all()
            if not distributions:
                return []
            return [item.guid for item in distributions]

    @staticmethod
    async def sum_distributed_quantity(item_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(func.sum(StoreDistributionListModel.quantity)).join(
                StoreDistributionModel,
                StoreDistributionListModel.distribution_id == StoreDistributionModel.id,
            ).filter(
                StoreDistributionListModel.batch_list_id == item_id,
                StoreDistributionModel.status == "Approved",
                StoreDistributionModel.is_deleted.is_(False),
                StoreDistributionListModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            total = result.scalar_one_or_none()
            return total if total else 0

    @staticmethod
    async def get_inventory_distribution_with_balance(inventory_id: int, campus_guid: str) -> List[str]:
        async with async_session_scope() as session:
            stmt = (
                select(StoreDistributionListModel)
                .join(StoreDistributionModel,
                      StoreDistributionListModel.distribution_id == StoreDistributionModel.id)
                .join(InventoryBatchListModel,
                      StoreDistributionListModel.batch_list_id == InventoryBatchListModel.id)
                .filter(
                    StoreDistributionListModel.is_deleted.is_(False),
                    StoreDistributionModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    StoreDistributionModel.campus_guid == campus_guid,
                    StoreDistributionModel.status == 'Approved',
                    StoreDistributionListModel.balance > 0
                )
                .order_by(StoreDistributionListModel.id.asc())
            )
            result = await session.execute(stmt)
            distributions = result.scalars().all()
            return distributions

    @staticmethod
    async def all_inventory_distributions(inventory_id: int, campus_guid: int):
        async with async_session_scope() as session:
            stmt = (
                select(StoreDistributionListModel)
                .join(StoreDistributionModel,
                      StoreDistributionModel.id == StoreDistributionListModel.distribution_id)
                .join(InventoryBatchListModel,
                      InventoryBatchListModel.id == StoreDistributionListModel.batch_list_id)
                .filter(
                    StoreDistributionModel.is_deleted.is_(False),
                    StoreDistributionListModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    StoreDistributionModel.campus_guid == campus_guid,
                    StoreDistributionModel.status == 'Approved',
                    StoreDistributionListModel.balance > 0
                )
                .order_by(StoreDistributionListModel.id.asc())
            )
            result = await session.execute(stmt)
            return result.scalars().all()


StoreDistributionListBase = StoreDistributionListService(StoreDistributionListModel)
