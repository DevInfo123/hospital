from pyexpat.errors import messages

import strawberry

from src.helpers.others import datetime_now, decode_base64, is_excel_file, process_base64_excel
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, ForwardStatusInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.inventories.inputs import UpdateInventoryBalanceIn
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_batch_list.inputs import InventoryBatchListIn
from src.modules.inventory_batch_list.services import InventoryBatchListBase
from src.modules.inventory_batches.inputs import InventoryBatchInput, InventoryBatchIn, ImportInventoryBatchInput
from src.modules.inventory_batches.services import InventoryBatchBase
from src.modules.inventory_batches.types import InventoryBatchNode
from src.modules.inventory_records.inputs import InventoryRecordInput
from src.modules.inventory_records.services import InventoryRecordBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class InventoryBatchQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_BATCHES'])])
    async def get_inventory_batches(self, pagination: PaginationInput) -> Response[PaginationNode[InventoryBatchNode]]:
        try:
            data = await InventoryBatchBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InventoryBatchNode],
                search_columns={'batch_number'}
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Inventory Batch Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_BATCH'])])
    async def get_inventory_batch(self, guid: str) -> Response[InventoryBatchNode]:
        try:
            data = InventoryBatchBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Inventory Batch Retrieved Successfully",
            data=data
        )


@strawberry.type
class InventoryBatchMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INVENTORY_BATCH'])])
    async def register_inventory_batch(self, inputs: InventoryBatchInput, info: Info) -> Response[InventoryBatchNode]:
        try:
            d_input = inputs.__dict__
            # d_input['status'] = 'Reviewing'
            items = d_input['items']
            del d_input['items']
            if len(items) == 0:
                return Response(status=True, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            inventory_items = []
            for item in items:
                data = item.__dict__
                inventory = await InventoryBase.get(data['inventory_guid'])
                if not inventory:
                    return Response(status=True, code=ResponseCode.BAD_REQUEST,
                                    message="Some of inventory items are missing",
                                    data=None)
                if data['expire_date'] in [None, ""]:
                    if inventory.is_expired:
                        return Response(status=True, code=ResponseCode.BAD_REQUEST,
                                        message=f"{inventory.name} May Expire please provide expire date",
                                        data=None)
                data['inventory_id'] = inventory.id
                del data['inventory_guid']
                data['batch_id'] = 0
                data['balance'] = data['quantity']
                inventory_items.append(InventoryBatchListIn(**data))
            r_input = InventoryBatchIn(**d_input)
            register = await InventoryBatchBase.save_records([r_input], info, {'batch_number'})
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await InventoryBatchListBase.get_batch_item_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await InventoryBatchListBase.get(i)
                            if itm:
                                await InventoryBatchListBase.delete(itm, info)
                for item in inventory_items:
                    item.batch_id = register.id
                await InventoryBatchListBase.save_records(inventory_items, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Inventory Batch Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INVENTORY_BATCH'])])
    async def import_inventory_batch(self, inputs: ImportInventoryBatchInput, info: Info) -> Response[None]:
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
            items = process_base64_excel(decoded_file, ['Name','Expire Date','Quantity','Buying Price','Selling Price'])
            if isinstance(items, Response):
                return items

            inventory_items = []
            for data in items:
                inventory = await InventoryBase.is_exist({'name': data['name']})
                if not inventory:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"{data['name']} is not exist in inventory list",
                                    data=None)

                if data['expire_date'] in [None, ""]:
                    if inventory.is_expired:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                        message=f"{inventory.name} May Expire please provide expire date",
                                        data=None)
                data['inventory_id'] = inventory.id
                del data['name']
                data['batch_id'] = 0
                data['balance'] = data['quantity']
                inventory_items.append(InventoryBatchListIn(**data))
            r_input = InventoryBatchIn(**d_input)
            register = await InventoryBatchBase.save_records([r_input], info, {'batch_number'})
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await InventoryBatchListBase.get_batch_item_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await InventoryBatchListBase.get(i)
                            if itm:
                                await InventoryBatchListBase.delete(itm, info)
                for item in inventory_items:
                    item.batch_id = register.id
                await InventoryBatchListBase.save_records(inventory_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)

        return Response(status=True, code=ResponseCode.SUCCESS, message=f"Inventory Batch Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['SUBMIT_INVENTORY_BATCH'])])
    async def submit_inventory_batch(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            await InventoryBatchBase.save_records([inputs], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Inventory Batch forwarded successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['APPROVE_INVENTORY_BATCH'])])
    async def approve_inventory_batch(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            if inputs.status != 'Approved' and inputs.reason is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Please Provide Reason", data=None)
            batches = await InventoryBatchBase.save_records([inputs], info)
            for item in batches.batch_items:
                if not item.inventory.balance:
                    item.inventory.balance = 0
                balance = UpdateInventoryBalanceIn(**{
                    'guid': item.inventory.guid,
                    'balance': (item.inventory.balance + item.quantity)
                })
                save_item = await InventoryBase.save_records([balance], info)
                await InventoryBase.update(save_item, {'price': item.selling_price}, info)
                if save_item and inputs.status == 'Approved':
                    inv_rec_input = InventoryRecordInput(**{
                        'inventory_id': item.inventory.id,
                        'description': f"Item Received",
                        'type': 'R',
                        'quantity': item.quantity,
                        'balance': save_item.balance,
                        'reference': f"BATCH#{batches.batch_number}"
                    })
                    await InventoryRecordBase.save_records([inv_rec_input], info)


        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message=f"Inventory Batch {inputs.status} successful",
                        data=None)
