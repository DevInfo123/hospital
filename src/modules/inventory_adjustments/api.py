import asyncio
import random

import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode, ForwardStatusInput
from src.modules.campus_stores.services import CampusStoreBase
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_adjustments.input import InventoryAdjustmentInput, InventoryAdjustmentIn
from src.modules.inventory_adjustments.services import InventoryAdjustmentBase
from src.modules.inventory_adjustments.type import InventoryAdjustmentNode
from src.setup.redis import get_redis_data, generate_serial_number
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InventoryAdjustmentQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_ADJUSTMENTS'])])
    async def get_inventory_adjustments(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[InventoryAdjustmentNode]]:
        try:
            where_content = {}
            if pagination.filter is not None:
                if pagination.filter.key == 'dispensing_zone':
                    zone = await DispensingZoneBase.is_exist(
                        {'name': pagination.filter.value, 'campus_guid': info.context.user.campus})
                    if zone:
                        pagination.filter.key = 'dispensing_zone_id'
                        pagination.filter.value = zone.id
                    else:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Dispensing Zone not found", data=None)
                elif pagination.filter.key == 'campus':
                    where_content = {
                        "campus_guid": info.context.user.campus,
                    }
                elif pagination.filter.key == 'store':
                    where_content = {
                        "request_from": "Main Store",
                    }
            search_columns = ['inventory.name']  # define search column here
            data = await InventoryAdjustmentBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[InventoryAdjustmentNode],
                relationships_to_join=["inventory"],  # Add any necessary relationships to join
                fields_to_load=[],  # Specify the fields to load
                where_content=where_content,
                with_creator=True,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(status=True, code=ResponseCode.SUCCESS, message="Success",
                        data=data)

@strawberry.type
class InventoryAdjustmentMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INVENTORY_ADJUSTMENT'])])
    async def register_inventory_adjustment(self, inputs: InventoryAdjustmentInput, info: Info) -> Response[None]:
        try:
            d_input = inputs.__dict__
            if inputs.campus_store_guid not in [None, '']:
                store = await CampusStoreBase.get(d_input['campus_store_guid'])
                if not store:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Campus Store not found", data=None)
                if store.balance < d_input['quantity']:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{store.balance} is the balance remained to this store", data=None)
                del d_input['dispensing_zone_stock_guid']
                del d_input['campus_store_guid']
                d_input['campus_store_id'] = store.id
                del d_input['inventory_guid']
                d_input['inventory_id'] = store.inventory_id
                campus = await get_redis_data('campuses', store.campus_guid)
                d_input['campus_guid'] = campus['guid']
                d_input['request_from'] = f"{campus['code']} Store"
                d_input['balance'] = store.balance
                check = await InventoryAdjustmentBase.is_exist({'inventory_id': d_input['inventory_id'], 'campus_guid': d_input['campus_guid']},False)
                if check:
                    for d in check:
                        if d.status in ['Draft', 'Submitted']:
                            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                            message="There is Still Pending Request For this Item", data=None)
            elif inputs.dispensing_zone_stock_guid  not in [None, '']:
                stock = await DispensingZoneStockBase.get(d_input['dispensing_zone_stock_guid'])
                if not stock:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Dispensing zone stock not found", data=None)
                if stock.balance < d_input['quantity']:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{stock.balance} is the balance remained in stock", data=None)
                del d_input['dispensing_zone_stock_guid']
                del d_input['campus_store_guid']
                del d_input['inventory_guid']
                d_input['dispensing_zone_id'] = stock.dispensing_zone_id
                d_input['inventory_id'] = stock.inventory_id
                zone = await DispensingZoneBase.by_id(stock.dispensing_zone_id)
                d_input['request_from'] = f"{zone.campus_name} - {zone.name}"
                d_input['balance'] = stock.balance
                check = await InventoryAdjustmentBase.is_exist({'inventory_id': d_input['inventory_id'], 'dispensing_zone_id': d_input['dispensing_zone_id']}, False)
                if check:
                    for d in check:
                        if d.status in ['Draft', 'Submitted']:
                            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="There is Still Pending Request For this Item", data=None)
            else:
                inventory = await InventoryBase.get(d_input['inventory_guid'])
                if not inventory:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Inventory not found",
                                    data=None)

                if inventory.balance < d_input['quantity']:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{inventory.balance} is the balance remained in stock", data=None)
                d_input['inventory_id'] = inventory.id
                d_input['balance'] = inventory.balance
                d_input['request_from'] = "Main Store"
                del d_input['campus_store_guid']
                del d_input['inventory_guid']
                del d_input['dispensing_zone_stock_guid']
                check = await InventoryAdjustmentBase.is_exist({'inventory_id': d_input['inventory_id'], 'request_from': d_input['request_from']}, False)
                if check:
                    for d in check:
                        if d.status in ['Draft', 'Submitted']:
                            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="There is Still Pending Request For this Item", data=None)
            if inputs.guid is None or inputs.guid == '':
                d_input['status'] = '-'
                d_input['number'] = await generate_serial_number('adjustment')
                # d_input['number'] = f"TEMP-{random.randint(10000, 99999)}"
            else:
                rec = await InventoryAdjustmentBase.get(inputs.guid)
                d_input['number'] = rec.number
            r_input = InventoryAdjustmentIn(**d_input)
            # print(r_input)
            if inputs.quantity < 1:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{inputs.quantity} is invalid quantity", data=None)
            save = await InventoryAdjustmentBase.save_records([r_input], info)
            if save:
                r_input.guid = save.guid
                r_input.status = "Submitted"
                await InventoryAdjustmentBase.save_records([r_input], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Inventory Batch Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['SUBMIT_INVENTORY_ADJUSTMENT'])])
    async def submit_inventory_adjustment(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            save = await InventoryAdjustmentBase.save_records([inputs], info)
            if save:
                number = await generate_serial_number('adjustment')
                await InventoryAdjustmentBase.update(save, {"number": number}, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Adjustment submitted successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['APPROVE_INVENTORY_ADJUSTMENT'])])
    async def approve_inventory_adjustment(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            check = await InventoryAdjustmentBase.get(inputs.guid)
            if not check:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Adjustment not found",
                                data=None)
            if check.status != 'Submitted':
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Adjustment already approved",
                                data=None)
            if check.quantity < 1:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{check.quantity} is invalid quantity", data=None)
            if inputs.status != 'Approved' and inputs.reason is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Please Provide Reason", data=None)
            send_data = None
            if inputs.status == 'Approved':
                if check.campus_store_id is not None:
                    store = await CampusStoreBase.by_id(check.campus_store_id)
                    if store is None:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Campus Store not found", data=None)
                    if store.balance < check.quantity:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{store.balance} is the balance remained to this store", data=None)
                    dispensing_data = {
                        'reference': check.number,
                        'user': info.context.user.id,
                        'description': check.remark,
                        'type': "A",
                        'campus_store_guid': store.guid,
                        'data': [
                            {
                                'inventory_id': check.inventory_id,
                                'quantity': check.quantity,
                            }
                        ]
                    }
                elif check.dispensing_zone_id is not None:
                    stock = await DispensingZoneStockBase.is_exist({'inventory_id': check.inventory_id, 'dispensing_zone_id': check.dispensing_zone_id})
                    if stock is None:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Campus Store not found", data=None)
                    if stock.balance < check.quantity:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"{stock.balance} is the balance remained to this store", data=None)
                    zone = await DispensingZoneBase.by_id(check.dispensing_zone_id)
                    dispensing_data = {
                        'reference': check.number,
                        'user': info.context.user.id,
                        'description': check.remark,
                        'type': "A",
                        'dispensing_zone_guid': zone.guid,
                        'data': [
                            {
                                'inventory_id': check.inventory_id,
                                'quantity': check.quantity,
                            }
                        ]
                    }
                else:
                    inventory = await InventoryBase.by_id(check.inventory_id)
                    if inventory is None:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Inventory Not Found", data=None)
                    dispensing_data = {
                        'reference': check.number,
                        'user': info.context.user.id,
                        'description': check.remark,
                        'type': "A",
                        'inventory_guid': inventory.guid,
                        'data': [
                            {
                                'inventory_id': check.inventory_id,
                                'quantity': check.quantity,
                            }
                        ]
                    }
                await InventoryAdjustmentBase.save_records([inputs], info)
                asyncio.create_task(DispensingZoneStockBase.receive_rabbitmq_inventory_dispensing(dispensing_data))
            else:
                reason = {
                    'remark': f"{check.remark}, Reason: {inputs.reason}"
                }
                save = await InventoryAdjustmentBase.save_records([inputs], info)
                if save:
                    await InventoryAdjustmentBase.update(save, reason, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message=f"Adjustment {inputs.status} successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_INVENTORY_ADJUSTMENT'])])
    async def delete_inventory_adjustment(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await InventoryAdjustmentBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await InventoryAdjustmentBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None)