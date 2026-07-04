from typing import List

from sqlalchemy import func, select

from src.models import InventoryOrderDistributionModel, StoreDistributionListModel, StoreDistributionModel, \
    InventoryOrderModel, InventoryOrderListModel, InventoryBatchListModel, InventoryBatchModel
from src.modules import ModuleBase
from src.modules.inventory_order_distributions.inputs import InventoryOrderDistributionInput
from src.setup.database import async_session_scope


class InventoryOrderDistributionService(ModuleBase[InventoryOrderDistributionModel, InventoryOrderDistributionInput, InventoryOrderDistributionInput]):
    @staticmethod
    async def sum_order_distributed_item_balance(distribution_item_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(func.sum(InventoryOrderDistributionModel.balance)).filter(
                InventoryOrderDistributionModel.distribution_item_id == distribution_item_id,
                InventoryOrderDistributionModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            total = result.scalar_one_or_none()
            return total if total else 0

    @staticmethod
    async def get_inventory_distribution(inventory_id: int, dispensing_zone_id: int):
        async with async_session_scope() as session:
            stmt = (
                select(InventoryOrderDistributionModel)
                .join(InventoryOrderListModel,
                      InventoryOrderListModel.id == InventoryOrderDistributionModel.order_item_id)
                .join(InventoryOrderModel,
                      InventoryOrderModel.id == InventoryOrderListModel.inventory_order_id)
                .filter(
                    InventoryOrderDistributionModel.is_deleted.is_(False),
                    InventoryOrderListModel.is_deleted.is_(False),
                    InventoryOrderModel.is_deleted.is_(False),
                    InventoryOrderListModel.inventory_id == inventory_id,
                    InventoryOrderModel.dispensing_zone_id == dispensing_zone_id,
                    InventoryOrderModel.status == 'Approved',
                    InventoryOrderDistributionModel.balance > 0
                )
                .order_by(InventoryOrderDistributionModel.id.asc())
            )
            result = await session.execute(stmt)
            return result.scalars().all()

    @staticmethod
    async def get_inventory_distribution_for_restore(inventory_id: int, dispensing_zone_id: int):
        async with async_session_scope() as session:
            stmt = (
                select(InventoryOrderDistributionModel)
                .join(InventoryOrderListModel,
                      InventoryOrderListModel.id == InventoryOrderDistributionModel.order_item_id)
                .join(InventoryOrderModel,
                      InventoryOrderModel.id == InventoryOrderListModel.inventory_order_id)
                .filter(
                    InventoryOrderDistributionModel.is_deleted.is_(False),
                    InventoryOrderListModel.is_deleted.is_(False),
                    InventoryOrderModel.is_deleted.is_(False),
                    InventoryOrderListModel.inventory_id == inventory_id,
                    InventoryOrderModel.dispensing_zone_id == dispensing_zone_id,
                    InventoryOrderModel.status == 'Approved',
                )
                .order_by(InventoryOrderDistributionModel.id.desc())
            )
            result = await session.execute(stmt)
            return result.scalars().all()

    @staticmethod
    async def get_inventory_price(inventory_id: int):
        async with async_session_scope() as session:
            stmt = select(InventoryBatchListModel).join(InventoryBatchModel,
                      InventoryBatchModel.id == InventoryBatchListModel.batch_id).filter(
                    InventoryBatchModel.is_deleted.is_(False),
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchListModel.inventory_id == inventory_id,
                    InventoryBatchModel.status == 'Approved'
                ).order_by(InventoryBatchListModel.id.desc()).limit(1)

            result = await session.execute(stmt)
            return result.scalars().all()


InventoryOrderDistributionBase = InventoryOrderDistributionService(InventoryOrderDistributionModel)
