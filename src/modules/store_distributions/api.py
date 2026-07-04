import random
from pyexpat.errors import messages
from typing import List
import strawberry
from sqlalchemy import func, select
from src.helpers.others import decode_base64, is_excel_file, process_base64_excel
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, ForwardStatusInput
from src.helpers.strawberry_types import PaginationNode
from src.models import InventoryBatchListModel, InventoryModel, InventoryBatchModel
from src.modules.campus_stores.input import CampusStoreIn, UpdateCampusStoreIn
from src.modules.campus_stores.services import CampusStoreBase
from src.modules.inventories.inputs import UpdateInventoryBalanceIn
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_batch_list.inputs import UpdateInventoryBatchListInFullDistributedInput
from src.modules.inventory_batch_list.services import InventoryBatchListBase
from src.modules.inventory_batch_list.types import InventoryBatchListNode, InventoryForDistributionListNode
from src.modules.inventory_batches.services import InventoryBatchBase
from src.modules.inventory_batches.types import InventoryBatchNode
from src.modules.inventory_records.inputs import InventoryRecordInput
from src.modules.inventory_records.services import InventoryRecordBase
from src.modules.store_distribution_list.inputs import StoreDistributionListIn
from src.modules.store_distribution_list.services import StoreDistributionListBase
from src.modules.store_distributions.inputs import StoreDistributionInput, StoreDistributionIn, \
    UpdateStoreDistributionIn, ImportStoreDistributionInput
from src.modules.store_distributions.services import StoreDistributionBase
from src.modules.store_distributions.types import StoreDistributionNode, StoreCampusDistributionNode
from src.setup.database import async_session_scope
from src.setup.redis import generate_serial_number, get_redis_data
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class StoreDistributionQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_STORE_DISTRIBUTIONS'])])
    async def get_store_distributions(self, pagination: PaginationInput) -> \
            Response[PaginationNode[StoreDistributionNode]]:
        try:
            data = await StoreDistributionBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[StoreDistributionNode],
                search_columns={'number'}
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Store Distribution Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_CAMPUS_DISTRIBUTIONS'])])
    async def get_campus_distributions(self, pagination: PaginationInput, info: Info) -> \
            Response[PaginationNode[StoreCampusDistributionNode]]:
        try:
            where_data = {
                'campus_guid': info.context.user.campus
            }
            data = await StoreDistributionBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[StoreCampusDistributionNode],
                search_columns={'number'},
                where_content=where_data
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Store Distribution Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['ADD_STORE_DISTRIBUTION'])])
    async def get_inventory_for_distribution(self) -> Response[List[InventoryForDistributionListNode]]:
        try:
            async with async_session_scope() as session:
                stmt = select(
                    func.max(InventoryModel.name).label('name'),
                    func.max(InventoryModel.balance).label('balance'),
                    func.max(InventoryBatchModel.batch_number).label('batch_number'),
                    func.max(InventoryBatchListModel.selling_price).label('selling_price'),
                    func.max(InventoryBatchListModel.guid).label('guid')
                ).join(
                    InventoryBatchModel,  # Join with InventoryModel
                    InventoryBatchListModel.batch_id == InventoryBatchModel.id  # Join condition
                ).join(
                    InventoryModel,  # Join with InventoryModel
                    InventoryBatchListModel.inventory_id == InventoryModel.id  # Join condition
                ).filter(
                    InventoryBatchListModel.is_deleted.is_(False),
                    InventoryBatchModel.status == 'Approved',
                    InventoryBatchListModel.is_full_distributed.is_(False)
                ).group_by(
                    InventoryBatchListModel.inventory_id,
                ).order_by(func.min(InventoryBatchListModel.expire_date).asc())

                # Execute the query
                result = await session.execute(stmt)
                # Fetch the results
                inventory_list = result.all()

                data = [
                    InventoryForDistributionListNode(
                        guid=row.guid,
                        name=row.name,
                        balance=row.balance,
                        batch_number=row.batch_number,
                        selling_price=row.selling_price  # Assuming you want to use selling_price as buying_price
                    )
                    for row in inventory_list
                ]

        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_STORE_DISTRIBUTION'])])
    async def get_store_distribution(self, guid: str) -> Response[StoreDistributionNode]:
        try:
            data = await StoreDistributionBase.get(guid)
            if data:
                for item in data.distribution_items:
                    item.batch_number = await InventoryBatchBase.get_number(item.batch_list.batch_id)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Store Distribution Retrieved Successfully",
            data=data
        )


@strawberry.type
class StoreDistributionMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_STORE_DISTRIBUTION'])])
    async def add_store_distribution(self, inputs: StoreDistributionInput, info: Info) -> Response[None]:
        try:
            d_input = inputs.__dict__
            # d_input['status'] = 'Reviewing'
            items = d_input['items']
            del d_input['items']
            if len(items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            campus_guid = info.context.user.campus
            d_input['campus_guid'] = campus_guid
            distribution_items = []
            for item in items:
                data = item.__dict__
                batch_item = await InventoryBatchListBase.get(data['batch_item_guid'])
                if not batch_item:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of batch items are missing",
                                    data=None)

                data['batch_list_id'] = batch_item.id
                del data['batch_item_guid']
                data['distribution_id'] = 0
                inventory = await InventoryBase.by_id(batch_item.inventory_id)
                # # sum all distributed quantity for this batch list to check if item have sufficient quantity
                # distributed_quantity = await StoreDistributionListBase.get_sum({'batch_list_id': batch_item.id, 'store_distribution.status': 'Approved'},
                #                                                                'quantity')
                # inventory =  await InventoryBase.by_id(batch_item.inventory_id)
                # if data['guid']:
                #     dist_item = await StoreDistributionListBase.get(data['guid'])
                #     distributed_quantity -= dist_item.quantity
                # if distributed_quantity > 0:
                #     remained_quantity = inventory.balance - distributed_quantity
                #     if data['quantity'] > remained_quantity:
                #         return Response(status=False, code=ResponseCode.BAD_REQUEST,
                #                         message=f"{batch_item.inventory.name} have remained {inventory.balance}, But {distributed_quantity} Already Distributed"
                #                                 f"So its not enough to accommodate requested quantity of "
                #                                 f"{data['quantity']}", data=None)

                if data['quantity'] > inventory.balance:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"{batch_item.inventory.name} have remained {inventory.balance}, "
                                            f"So its not enough to accommodate requested quantity of "
                                            f"{data['quantity']}",
                                    data=None)

                data['balance'] = data['quantity']
                distribution_items.append(StoreDistributionListIn(**data))

            if inputs.guid is None or inputs.guid == '':
                d_input['status'] = '-'
                d_input['number'] = f"TEMP-{random.randint(10000, 99999)}"
                r_input = StoreDistributionIn(**d_input)
            else:
                r_input = UpdateStoreDistributionIn(**d_input)

            register = await StoreDistributionBase.save_records([r_input], info)
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await StoreDistributionListBase.get_store_distribution_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await StoreDistributionListBase.get(i)
                            if itm:
                                await StoreDistributionListBase.delete(itm, info)
                for item in distribution_items:
                    item.distribution_id = register.id
                await StoreDistributionListBase.save_records(distribution_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Store Distribution Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['ADD_STORE_DISTRIBUTION'])])
    async def import_store_distribution(self, inputs: ImportStoreDistributionInput, info: Info) -> Response[None]:
        try:
            decoded_file = decode_base64(inputs.base64ExcelFile)
            if not isinstance(decoded_file, bytes):
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                message="Invalid file format or corrupted file.")

            if not is_excel_file(decoded_file):
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                message="Please provide a valid excel file.")
            d_input = inputs.__dict__
            del d_input['base64ExcelFile']
            items = process_base64_excel(decoded_file,
                                         ['Name', 'Quantity', 'Selling Price'])
            if isinstance(items, Response):
                return items
            if len(items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            campus_guid = info.context.user.campus
            d_input['campus_guid'] = campus_guid
            distribution_items = []
            for data in items:
                batch_item = await StoreDistributionBase.get_inventory_batch_item_by_inventory_name(data['name'])
                if not batch_item:
                    return Response(status=True, code=ResponseCode.BAD_REQUEST,
                                    message=f"{data['name']} is not exist in any inventory batch",
                                    data=None)

                data['batch_list_id'] = batch_item.id
                del data['name']
                data['distribution_id'] = 0
                # sum all distributed quantity for this batch list to check if item have sufficient quantity
                distributed_quantity = await StoreDistributionListBase.get_sum({'batch_list_id': batch_item.id, 'store_distribution.status': 'Approved'},
                                                                               'quantity')

                if distributed_quantity > 0:
                    remained_quantity = batch_item.quantity - distributed_quantity
                    if data['quantity'] > remained_quantity:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                        message=f"{batch_item.inventory.name} have remained {remained_quantity}, "
                                                f"So its not enough to accommodate requested quantity of "
                                                f"{data['quantity']}", data=None)

                if data['quantity'] > batch_item.quantity:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"{batch_item.inventory.name} have remained {batch_item.quantity}, "
                                            f"So its not enough to accommodate requested quantity of "
                                            f"{data['quantity']}",
                                    data=None)

                data['balance'] = data['quantity']
                distribution_items.append(StoreDistributionListIn(**data))

            if inputs.guid is None or inputs.guid == '':
                d_input['status'] = '-'
                d_input['number'] = f"TEMP-{random.randint(10000, 99999)}"
                r_input = StoreDistributionIn(**d_input)
            else:
                r_input = UpdateStoreDistributionIn(**d_input)

            register = await StoreDistributionBase.save_records([r_input], info)
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await StoreDistributionListBase.get_store_distribution_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await StoreDistributionListBase.get(i)
                            if itm:
                                await StoreDistributionListBase.delete(itm, info)
                for item in distribution_items:
                    item.distribution_id = register.id
                await StoreDistributionListBase.save_records(distribution_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)

        return Response(status=True, code=ResponseCode.SUCCESS, message="Store Distribution Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['SUBMIT_STORE_DISTRIBUTION'])])
    async def submit_store_distribution(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            save = await StoreDistributionBase.save_records([inputs], info)
            if save:
                number = await generate_serial_number('store_distribution')
                await StoreDistributionBase.update(save, {"number": number}, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Store Distribution {inputs.status} successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['APPROVE_STORE_DISTRIBUTION'])])
    async def approve_store_distribution(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            check = await StoreDistributionBase.get(inputs.guid)
            if not check:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Store Order not found",
                                data=None)
            if check.status == 'Approved':
                return Response(status=False, code=ResponseCode.BAD_REQUEST,message="Order already approved", data=None)
            if inputs.status != 'Approved' and inputs.reason is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Please Provide Reason", data=None)
            distribution = await StoreDistributionBase.save_records([inputs], info)
            if inputs.status == 'Approved':
                for item in distribution.distribution_items:
                    campus_store = await CampusStoreBase.is_exist({'campus_guid': distribution.campus_guid,
                                                                   'inventory_id': item.batch_list.inventory_id})
                    if campus_store:
                        if not campus_store.balance:
                            campus_store.balance = 0
                        rec_in = UpdateCampusStoreIn(**{
                            'guid': campus_store.guid,
                            'balance': (campus_store.balance + item.quantity)
                        })
                        save_item = await CampusStoreBase.save_records([rec_in], info)
                    else:
                        rec_in = CampusStoreIn(**{
                            'campus_guid': distribution.campus_guid,
                            'inventory_id': item.batch_list.inventory_id,
                            'balance': item.quantity
                        })
                        save_item = await CampusStoreBase.save_records([rec_in], info)
                    if save_item:
                        balance = UpdateInventoryBalanceIn(**{
                            'guid': item.batch_list.inventory.guid,
                            'balance': (item.batch_list.inventory.balance - item.quantity)
                        })
                        inv_rec_input = []
                        update_inventory_balance = await InventoryBase.save_records([balance], info)
                        if update_inventory_balance:
                            # get store
                            store = await get_redis_data('campuses', distribution.campus_guid)
                            # Insert Inventory Records
                            inv_rec_input.append(InventoryRecordInput(**{
                                'inventory_id': item.batch_list.inventory_id,
                                'description': f"Transferred to - {store['code']} Store",
                                'quantity': item.quantity,
                                'type': 'T',
                                'balance': update_inventory_balance.balance,
                                'reference': f"DISTRIBUTION#: {distribution.number}"
                            }))
                            inv_rec_input.append(InventoryRecordInput(**{
                                'inventory_id': item.batch_list.inventory_id,
                                'description': f"Item Received",
                                'type': 'R',
                                'quantity': item.quantity,
                                'campus_guid': distribution.campus_guid,
                                'balance': update_inventory_balance.balance,
                                'reference': f"DISTRIBUTION#: {distribution.number}"
                            }))
                            await InventoryRecordBase.save_records(inv_rec_input, info)
                            distributed_quantity = await StoreDistributionListBase.sum_distributed_quantity(item.batch_list_id)
                            full_quantity = distributed_quantity
                            if item.batch_list.quantity >= full_quantity:
                                if item.batch_list.quantity == full_quantity:
                                    await InventoryBatchListBase.update(item.batch_list, {'is_full_distributed': True},
                                                                        info)
                            else:
                                previous_distribution = distributed_quantity - item.quantity
                                remained_quantity = distributed_quantity - item.batch_list.quantity
                                accepted_quantity = item.batch_list.quantity - previous_distribution
                                await InventoryBatchListBase.update(item.batch_list, {'is_full_distributed': True}, info)
                                await StoreDistributionListBase.update(item, {'quantity': accepted_quantity, 'balance': accepted_quantity}, info)
                                distributions = await InventoryBatchListBase.get_un_distributed_inventory_batches(
                                    item.batch_list.inventory_id)
                                distribution_items = []
                                for batch in distributions:
                                    distributed_quantity = await StoreDistributionListBase.sum_distributed_quantity(batch.id)
                                    full_quantity = distributed_quantity + remained_quantity
                                    if batch.quantity >= full_quantity:
                                        if batch.quantity == full_quantity:
                                            await InventoryBatchListBase.update(batch, {'is_full_distributed': True}, info)
                                        data = {
                                            'batch_list_id': batch.id,
                                            'distribution_id': check.id,
                                            'balance': remained_quantity,
                                            'selling_price': item.selling_price,
                                            'quantity': remained_quantity,
                                        }
                                        distribution_items.append(StoreDistributionListIn(**data))
                                        break
                                    else:
                                        await InventoryBatchListBase.update(batch, {'is_full_distributed': True}, info)
                                        accepted_quantity = full_quantity - batch.quantity
                                        data = {
                                            'batch_list_id': batch.id,
                                            'distribution_id': check.id,
                                            'balance': accepted_quantity,
                                            'selling_price': item.selling_price,
                                            'quantity': accepted_quantity,
                                        }
                                        distribution_items.append(StoreDistributionListIn(**data))
                                    remained_quantity -= accepted_quantity
                                if distribution_items:
                                    await StoreDistributionListBase.save_records(distribution_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Store Distribution {inputs.status} successful",
                        data=None)
