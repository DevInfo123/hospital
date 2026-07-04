from typing import List

import strawberry

from src.helpers.response import Response, ResponseCode
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_batch_list.inputs import UpdateInventoryBatchListPriceInput
from src.modules.inventory_batch_list.services import InventoryBatchListBase
from src.modules.inventory_batch_list.types import InventoryBatchListNode
from src.modules.store_distribution_list.services import StoreDistributionListBase
from src.setup.security import UserAuthExtension, Info


@strawberry.type
class InventoryBatchListQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_BATCH_HISTORY'])])
    async def get_inventory_batch_history(self, inventory_guid: str) -> Response[List[InventoryBatchListNode]]:
        try:
            inventory = await InventoryBase.get(inventory_guid)
            if inventory is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Inventory",
                    data=None
                )
            data = []
            batch_lists = await InventoryBatchListBase.is_exist(query={'inventory_id': inventory.id},sort_by=("id", "asc"), return_one=False)
            if batch_lists:
                for batch_list in batch_lists:
                    if batch_list.balance > 0:
                        data.append(batch_list)

        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data)


@strawberry.type
class InventoryBatchListMutation:
    @strawberry.field(extensions=[UserAuthExtension(['UPDATE_INVENTORY_BATCH_ITEM_PRICE'])])
    async def update_inventory_batch_item_price(self, inputs: UpdateInventoryBatchListPriceInput, info: Info) -> Response[None]:
        item = await InventoryBatchListBase.get(inputs.guid)
        if item is None:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Unknown Inventory",
                data=None
            )
        if item.quantity <= 0:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Item Balance is already Finished",
                data=None
            )
        await InventoryBatchListBase.update(item, {'selling_price': inputs.price}, info)
        await InventoryBase.update(item.inventory, {'price': inputs.price}, info)
        store_items = await StoreDistributionListBase.is_exist(query={'batch_list_id': item.id}, return_one=False)
        if store_items:
            for store_item in store_items:
                await StoreDistributionListBase.update(store_item,{'selling_price': inputs.price}, info)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message=f"{item.inventory.name} Price updated successful",
            data=None)

