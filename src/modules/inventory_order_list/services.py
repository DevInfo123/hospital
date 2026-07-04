from typing import List

from sqlalchemy import select, func

from src.models import StoreDistributionListModel, StoreDistributionModel
from src.models.inventory_order_list import InventoryOrderListModel
from src.modules import ModuleBase
from src.modules.inventory_order_list.inputs import InventoryOrderListInput
from src.modules.store_distribution_list.inputs import StoreDistributionListInput
from src.setup.database import async_session_scope


class InventoryOrderListService(
    ModuleBase[InventoryOrderListModel, InventoryOrderListInput, InventoryOrderListInput]):
    @staticmethod
    async def get_inventory_order_item_guids(order_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(InventoryOrderListModel).filter(
                InventoryOrderListModel.inventory_order_id == order_id,
                InventoryOrderListModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            items = result.scalars().all()
            if not items:
                return []
            return [item.guid for item in items]


InventoryOrderListBase = InventoryOrderListService(InventoryOrderListModel)
