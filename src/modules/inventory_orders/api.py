import random
from typing import List

import strawberry
from sqlalchemy import func, select

from src.helpers.others import to_dict, decode_base64, is_excel_file, process_base64_excel
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, ForwardStatusInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.campus_stores.services import CampusStoreBase
from src.modules.dispensing_zone_stocks.input import DispensingZoneStockIn
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_order_distributions.inputs import InventoryOrderDistributionInput
from src.modules.inventory_order_distributions.services import InventoryOrderDistributionBase
from src.modules.inventory_order_list.inputs import InventoryOrderListIn
from src.modules.inventory_order_list.services import InventoryOrderListBase
from src.modules.inventory_orders.inputs import InventoryOrderInput, InventoryOrderIn, UpdateInventoryOrderIn, \
    InventoryOrderAnalysisInput, ApproveInventoryOrderInput, ImportInventoryOrderInput
from src.modules.inventory_orders.services import InventoryOrderBase
from src.modules.inventory_orders.types import InventoryOrderNode, InventoryOrderAnalysisNode
from src.modules.inventory_records.inputs import InventoryRecordInput
from src.modules.inventory_records.services import InventoryRecordBase
from src.modules.store_distribution_list.services import StoreDistributionListBase
from src.setup.redis import generate_serial_number, get_redis_data
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InventoryOrderQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_ORDERS'])])
    async def get_inventory_orders(self, pagination: PaginationInput, info: Info) -> \
            Response[PaginationNode[InventoryOrderNode]]:
        try:
            if pagination.filter is not None:
                if pagination.filter.key == 'dispensing_zone':
                    zone = await DispensingZoneBase.is_exist(
                        {'name': pagination.filter.value, 'campus_guid': info.context.user.campus})
                    if not zone:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Un located dispensing zone",
                            data=None
                        )
                    pagination.filter.key = 'dispensing_zone_id'
                    pagination.filter.value = zone.id
            where_content = {
                'dispensing_zone.campus_guid': info.context.user.campus
            }
            if pagination.content is not None:
                where_content[pagination.content.key] = pagination.content.value
            data = await InventoryOrderBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InventoryOrderNode],
                search_columns={'number'},
                relationships_to_join=['dispensing_zone'],
                where_content=where_content,
                with_creator=True,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_ORDER'])])
    async def get_inventory_order(self, guid: str) -> Response[InventoryOrderNode]:
        try:
            data = InventoryOrderBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['CHECK_INVENTORY_ORDER_ANALYSIS'])])
    async def check_inventory_order_analysis(self, guid: str, info: Info) -> Response[List[InventoryOrderAnalysisNode]]:
        order = await InventoryOrderBase.get(guid)
        if not order:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Order not found", data=None)
        if len(order.order_items) == 0:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="There is no any items found in this order", data=None)
        analysis = []
        for item in order.order_items:
            # check store available stock
            store_data = {
                "campus_guid": info.context.user.campus,
                'inventory_id': item.inventory_id,
            }
            stock = await CampusStoreBase.is_exist(store_data)
            quantity_available = 0
            acceptable_quantity = 0
            if stock:
                quantity_available = stock.balance
                if quantity_available > item.quantity:
                    acceptable_quantity = item.quantity
                else:
                    acceptable_quantity = quantity_available

            # check dispensing zone stock
            dispensing_data = {
                "dispensing_zone_id": order.dispensing_zone_id,
                'inventory_id': item.inventory_id,
            }
            dispensing = await DispensingZoneStockBase.is_exist(dispensing_data)
            dispensing_stock_available = 0
            if dispensing:
                dispensing_stock_available = dispensing.balance
            # print(to_dict(stock))
            item_data = {
                'order_item_guid': item.guid,
                'item_name': f"{item.inventory.name}",
                "quantity_available": quantity_available,
                "requested_quantity": item.quantity,
                "acceptable_quantity": acceptable_quantity,
                "dispensing_stock_available": dispensing_stock_available
            }
            analysis.append(InventoryOrderAnalysisInput(**item_data))
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"successful",
                        data=analysis)


@strawberry.type
class InventoryOrderMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_INVENTORY_ORDER'])])
    async def add_inventory_order(self, inputs: InventoryOrderInput, info: Info) -> Response[None]:
        try:
            d_input = inputs.__dict__
            zone = await DispensingZoneBase.is_exist(
                {'name': inputs.dispensing_zone, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{inputs.dispensing_zone} is not defined",
                    data=None
                )
            # d_input['status'] = 'Reviewing'
            items = d_input['items']
            del d_input['items']
            if len(items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            order_items = []
            for item in items:
                data = item.__dict__
                inventory = await InventoryBase.get(data['inventory_guid'])
                if not inventory:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of inventory are missing",
                                    data=None)

                data['inventory_id'] = inventory.id
                del data['inventory_guid']
                data['inventory_order_id'] = 0
                order_items.append(InventoryOrderListIn(**data))
            d_input['dispensing_zone_id'] = zone.id
            del d_input['dispensing_zone']
            if inputs.guid is None or inputs.guid == '':
                d_input['status'] = '-'
                d_input['number'] = f"TEMP-{random.randint(10000, 99999)}"
                r_input = InventoryOrderIn(**d_input)
            else:
                r_input = UpdateInventoryOrderIn(**d_input)
            register = await InventoryOrderBase.save_records([r_input], info)
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await InventoryOrderListBase.get_inventory_order_item_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await InventoryOrderListBase.get(i)
                            if itm:
                                await InventoryOrderListBase.delete(itm, info)
                for item in order_items:
                    item.inventory_order_id = register.id
                await InventoryOrderListBase.save_records(order_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Order Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['ADD_INVENTORY_ORDER'])])
    async def import_inventory_order(self, inputs: ImportInventoryOrderInput, info: Info) -> Response[None]:
        try:
            zone = await DispensingZoneBase.is_exist(
                {'name': inputs.dispensing_zone, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{inputs.dispensing_zone} is not defined",
                    data=None
                )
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
                                         ['Name', 'Quantity'])
            if isinstance(items, Response):
                return items
            if len(items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            order_items = []
            for data in items:
                inventory = await InventoryBase.is_exist({'name': data['name']})
                if not inventory:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"{data['name']} is not exits in inventory list",
                                    data=None)

                data['inventory_id'] = inventory.id
                del data['name']
                data['inventory_order_id'] = 0
                order_items.append(InventoryOrderListIn(**data))
            d_input['dispensing_zone_id'] = zone.id
            del d_input['dispensing_zone']
            if inputs.guid is None or inputs.guid == '':
                d_input['status'] = '-'
                d_input['number'] = f"TEMP-{random.randint(10000, 99999)}"
                r_input = InventoryOrderIn(**d_input)
            else:
                r_input = UpdateInventoryOrderIn(**d_input)
            register = await InventoryOrderBase.save_records([r_input], info)
            if register:
                if inputs.guid:
                    new_items_request = [rec.guid for rec in items]
                    current_items_request = await InventoryOrderListBase.get_inventory_order_item_guids(register.id)
                    missing_items = list(set(current_items_request) - set(new_items_request))
                    if missing_items:
                        for i in missing_items:
                            itm = await InventoryOrderListBase.get(i)
                            if itm:
                                await InventoryOrderListBase.delete(itm, info)
                for item in order_items:
                    item.inventory_order_id = register.id
                await InventoryOrderListBase.save_records(order_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Order Saved successful",
                        data=None)


    @strawberry.field(extensions=[UserAuthExtension(['SUBMIT_INVENTORY_ORDER'])])
    async def submit_inventory_order(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            save = await InventoryOrderBase.save_records([inputs], info)
            if save:
                if save.number.startswith("TEMP-"):
                    number = await generate_serial_number('order')
                    await InventoryOrderBase.update(save, {"number": number}, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Store Distribution {inputs.status} successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['APPROVE_INVENTORY_ORDER'])])
    async def approve_inventory_order(self, inputs: ApproveInventoryOrderInput, info: Info) -> Response[None]:
        if inputs.status != 'Approved' and inputs.reason is None:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Please Provide Reason", data=None)
        order = await InventoryOrderBase.get(inputs.guid)
        if not order:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Order not found", data=None)
        if len(order.order_items) == 0:
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="There is no any items found in this order", data=None)
        accepted_items = []
        c_data = inputs.__dict__
        items = c_data['items']
        del c_data['items']
        order_data = to_dict(order)
        available_items = order_data['order_items']
        for item in items:
            if item.quantity < 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Minimum quantity should be "
                                                                                     "greater than or equal zero",
                                data=None)

            if item.quantity == 0:
                continue

            matching_order_items = [
                rec for rec in available_items if rec['guid'] == item.item_guid
            ]
            if not matching_order_items:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Some of passed items do not exist in uploaded order",
                                data=None)
            registered_item = matching_order_items[0]
            if item.quantity > registered_item['quantity']:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message=f"{item.quantity} units of '{registered_item['inventory']['name']}' "
                                        f"were provided, exceeding the requested quantity of {registered_item['quantity']} unit(s).",
                                data=None)
            # check store available stock
            store_data = {
                "campus_guid": info.context.user.campus,
                'inventory_id': registered_item['inventory_id'],
            }
            stock = await CampusStoreBase.is_exist(store_data)
            if not stock:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message=f"'{registered_item['inventory']['name']}'"
                                        f" does not exist in store", data=None)
            if item.quantity > stock.balance:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message=f"You have remained with {stock.balance} units of '{registered_item['inventory']['name']}' "
                                        f"in your store, but {item.quantity} units provided exceeds stock balance.",
                                data=None)

            # append qualified entry
            accepted_items.append({
                'order_item_id': registered_item['id'],
                'balance': item.quantity,
                'distribution_item_id': 0
            })

        inv_rec_input = []
        register = await InventoryOrderBase.save_records([ForwardStatusInput(**c_data)], info)
        # register = await InventoryOrderBase.get(inputs.guid)
        if register:
            if inputs.status == "Approved":
                distribution_order_items = []
                dispensing_zone = order.dispensing_zone

                # store = await get_redis_data('campuses', dispensing_zone.campus_guid)
                if accepted_items:
                    for item in accepted_items:
                        order_item = [
                            rec for rec in available_items if rec['id'] == item['order_item_id']
                        ][0]
                        distributions = await StoreDistributionListBase.get_inventory_distribution_with_balance(
                            order_item['inventory_id'], info.context.user.campus)
                        if distributions:
                            quantity = item['balance']
                            for distribution in distributions:
                                distributed_balance = await InventoryOrderDistributionBase.sum_order_distributed_item_balance(distribution.id)
                                actual_balance = distribution.balance - distributed_balance
                                if actual_balance >= quantity:
                                    distribution_order_items.append(InventoryOrderDistributionInput(**{
                                        'order_item_id': item['order_item_id'],
                                        'balance': quantity,
                                        'distribution_item_id': distribution.id
                                    }))
                                    break
                                else:
                                    distribution_order_items.append(InventoryOrderDistributionInput(**{
                                        'order_item_id': item['order_item_id'],
                                        'balance': actual_balance,
                                        'distribution_item_id': distribution.id
                                    }))
                                quantity -= actual_balance
                        store_data = {
                            "campus_guid": info.context.user.campus,
                            'inventory_id': order_item['inventory_id'],
                        }
                        stock = await CampusStoreBase.is_exist(store_data)
                        # Insert Inventory Records
                        inv_rec_input.append(InventoryRecordInput(**{
                            'inventory_id': order_item['inventory_id'],
                            'description': f"Transferred to - {dispensing_zone.name.upper()}",
                            'quantity': item['balance'],
                            'type': 'T',
                            'campus_guid': dispensing_zone.campus_guid,
                            'balance': stock.balance - item['balance'],
                            'reference': f"ORDER#: {order.number}"
                        }))
                        # Update Store Stock
                        await CampusStoreBase.update(stock, {"balance": stock.balance - item['balance']}, info)
                        # check dispensing zone stock
                        dispensing_data = {
                            "dispensing_zone_id": order.dispensing_zone_id,
                            'inventory_id': order_item['inventory_id'],
                        }
                        dispensing_stock = await DispensingZoneStockBase.is_exist(dispensing_data)
                        if dispensing_stock:
                            if not dispensing_stock.balance:
                                dispensing_stock.balance = 0
                            save_item = await DispensingZoneStockBase.update(dispensing_stock,
                                                                             {
                                                                                 "balance": dispensing_stock.balance + item['balance']},
                                                                             info)
                        else:
                            rec_in = DispensingZoneStockIn(**{
                                'dispensing_zone_id': order.dispensing_zone_id,
                                'inventory_id': order_item['inventory_id'],
                                'balance': item['balance'],
                            })
                            save_item = await DispensingZoneStockBase.save_records([rec_in], info)

                        inv_rec_input.append(InventoryRecordInput(**{
                            'inventory_id': order_item['inventory_id'],
                            'description': f"Item Received",
                            'quantity': item['balance'],
                            'type': 'R',
                            'dispensing_id': save_item.dispensing_zone_id,
                            'balance': save_item.balance,
                            'reference': f"ORDER#: {order.number}"
                        }))
                        await InventoryRecordBase.save_records(inv_rec_input, info)
                        update_field = {
                            'quantity_provided': item['balance'],
                            'full_allocated': True if item['balance'] == order_item['quantity'] else False,
                        }
                        get_item = await InventoryOrderListBase.get(order_item['guid'])
                        await InventoryRecordBase.update(get_item, update_field, info)
                        await InventoryOrderDistributionBase.save_records(distribution_order_items, info)
            return Response(status=True, code=ResponseCode.SUCCESS,
                            message=f"Order# {order.number} {inputs.status} Successful",
                            data=None)
        return Response(status=False, code=ResponseCode.SUCCESS,
                        message=f"Failed to {'Approve' if inputs.status == 'Approved' else 'Reject'} Inventory Order",
                        data=None)
