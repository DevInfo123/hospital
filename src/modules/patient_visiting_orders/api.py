import random
from typing import List, Optional

import strawberry

from src.helpers.others import to_dict
from src.helpers.response import Response, ResponseCode, OtherResponse
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.modules.insurance_claims.services import InsuranceClaimBase
from src.modules.insurance_medicines.services import InsuranceMedicineBase
from src.modules.inventories.services import InventoryBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.modules.invoice_items.services import InvoiceItemBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.services import InvoiceBase
from src.modules.patent_visiting_medications.services import PatientVisitingMedicationBase
from src.modules.patient_file_movements.inputs import PatientFileMovementIn
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visiting_orders.inputs import ConfirmPatientVisitingOrderIn, UpdatePatientVisitingOrderItemIn, \
    PatientVisitingOrderItemInput
from src.modules.patient_visiting_orders.services import PatientVisitingOrderBase, PatientVisitingOrderItemsBase
from src.modules.patient_visiting_orders.types import PatientVisitingOrderNode, PatientVisitingOrderItemsNode
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension


@strawberry.type
class PatientVisitingOrderQuery:
    @strawberry.field(extensions=[UserAuthExtension(['RECEIVE_PATIENT_VISITING_ORDERS'])])
    async def receive_patient_visiting_orders(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[PatientVisitingOrderNode]]:
        try:
            if not pagination.filter or pagination.filter.key != 'file_to':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="File to is not defined",
                    data=None
                )
            where_content = {
                "visiting.campus_guid": info.context.user.campus,
                "is_received": False
            }
            order_by_columns = [("id", "asc")]
            data = await PatientVisitingOrderBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[PatientVisitingOrderNode],
                search_columns={'card_number'},
                relationships_to_join=['visiting'],
                where_content=where_content,
                order_by_columns=order_by_columns,
            )
            # print(str(data.statement))
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['RECEIVE_PATIENT_VISITING_ORDERS'])])
    async def receive_patient_visiting_order(self, guid: str) -> Response[PatientVisitingOrderNode]:
        try:
            data = await PatientVisitingOrderBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_ORDER_ITEMS'])])
    async def get_patient_visiting_order_items(self, order_guid: str, info: Info, rch_usage: Optional[bool] = False) -> Response[List[PatientVisitingOrderItemsNode]]:
        try:
            order = await PatientVisitingOrderBase.get(order_guid)
            if order is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Order is not Valid",
                    data=None)
            result = await PatientVisitingOrderItemsBase.is_exist(query={'order_id': order.id}, return_one=False)

            campus = info.context.user.campus
            zone = await DispensingZoneBase.is_exist(
                {"campus_guid": campus, "name": 'pharmacy' if not rch_usage else 'clinic'})

            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Dispensing Zone not defined",
                    data=None)

            if result:
                for rec in result:
                    inventory = await InventoryBase.is_exist({"name": rec.name})
                    if inventory:
                        stock = await DispensingZoneStockBase.is_exist({
                            "dispensing_zone_id": zone.id,
                            "inventory_id": inventory.id
                        })
                        if stock:
                            rec.available_stock = float(stock.balance or 0)
                        else:
                            rec.available_stock = 0
                    else:
                        rec.available_stock = 0

            node_collection = [
                PatientVisitingOrderItemsNode(
                    guid=r.guid,
                    name=r.name,
                    quantity=r.quantity,
                    discount=r.discount,
                    reference=r.reference,
                    price=r.price,
                    total_amount=r.total_amount,
                    available_stock=getattr(r, "available_stock", 0)
                )
                for r in result
            ] if result else None

            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Successfully",
                data=node_collection
            )
        except Exception as e:
            print(e)
            return Response(
                status=True,
                code=ResponseCode.INTERNAL_SERVER_ERROR,
                message="Something went wrong",
                data=None)


@strawberry.type
class PatientVisitingOrderMutation:
    @strawberry.field(extensions = [UserAuthExtension(['UPDATE_PATIENT_VISITING_ORDER_ITEM'])])
    async def update_patient_visiting_order_item(self, inputs: UpdatePatientVisitingOrderItemIn, info: Info) -> Response[None]:
        try:
            item = await PatientVisitingOrderItemsBase.get(inputs.guid)
            if not item:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Item does not exist",
                    data=None
                )
            inventory = await InventoryBase.get(item.reference)
            if not inventory:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Medication does not exist",
                    data=None
                )
            order = await PatientVisitingOrderBase.is_exist({'id': item.order_id})
            medication = await PatientVisitingMedicationBase.is_exist({'inventory_id': inventory.id, 'visiting_id': order.patient_visiting_id, 'status': False})
            if not medication:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Patient Medication does not exist",
                    data=None
                )

            if inputs.quantity > to_dict(medication.dosage.quantity):
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"QUANTITY MUST NOT EXCEED DOSAGE BALANCE {to_dict(medication.dosage.quantity)}",
                    data=None
                )

            # Check stock
            zone = await DispensingZoneBase.is_exist({'campus_guid': medication.visiting.campus_guid, 'name': order.file_to})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Undefined {order.file_to} Dispensing Zone",
                    data=None
                )
            stock = await DispensingZoneStockBase.is_exist({'dispensing_zone_id': zone.id, 'inventory_id': inventory.id})
            if not stock:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{inventory.name} does not exist in {order.file_to}",
                    data=None
                )

            if stock.balance < inputs.quantity:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{inventory.name} does not have enough stock for {inputs.quantity}, there is only {stock.balance}",
                    data=None
                )
            # medication
            # Check lab test insurance
            insurance = await InsuranceMedicineBase.is_exist({'insurance_id': order.visiting.insurance.id, 'inventory_id': inventory.id})
            insurance_coverage = insurance.price if insurance else 0
            pre_insurance_coverage = insurance.price if insurance else 0
            discount = 0
            insurance_max_quantity = 0
            if insurance:
                insurance_max_quantity = insurance.max_quantity if insurance.max_quantity else 0
            price = inputs.quantity * item.price
            if insurance_max_quantity > 0:
                if inputs.quantity > insurance_max_quantity:
                    insurance_coverage *= insurance_max_quantity
                else:
                    insurance_coverage *= inputs.quantity
                if insurance_coverage > price:
                    insurance_coverage = price
                    discount = 0
                else:
                    if insurance_coverage != 0:
                        if inputs.quantity > insurance_max_quantity:
                            discount = (item.price - insurance.price) * insurance_max_quantity
                        else:
                            discount = 0
            else:
                insurance_coverage *= inputs.quantity
                if insurance_coverage > price:
                    insurance_coverage = price
                    discount = 0
                else:
                    if insurance_coverage != 0:
                        discount = price - insurance_coverage

            inv_items = {
                'quantity': inputs.quantity,
                'price': item.price,
                'discount': discount,
                'total_amount': price,
                'insurance_cover': insurance_coverage
            }
            current_discount = order.discount - item.discount
            current_inv_amount = order.amount - item.total_amount
            current_inv_inc = order.insurance_coverage - item.insurance_cover

            update_data = {
                'amount': current_inv_amount + (inputs.quantity * item.price),
                'discount': current_discount + discount,
                'insurance_coverage': current_inv_inc + insurance_coverage,
            }
            # del order.order_items
            await PatientVisitingOrderBase.update(order, update_data, info)
            await PatientVisitingOrderItemsBase.update(item, inv_items, info)
            await PatientVisitingMedicationBase.update(medication, {'quantity': inputs.quantity, 'balance_dispensed': inputs.quantity}, info)
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Quantity Updated successful",
                data=None
            )
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Error Occurred during updating quantity",
                data=None
            )

    @strawberry.field(extensions=[UserAuthExtension(['CONFIRM_PATIENT_VISITING_ORDER'])])
    async def confirm_patient_visiting_order(self, inputs: ConfirmPatientVisitingOrderIn, info: Info, rch_usage: Optional[bool] = False) -> Response[None]:
        if inputs.status not in ('accepted', 'rejected'):
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Status must be accepted or rejected",
                data=None
            )
        order = await PatientVisitingOrderBase.get(inputs.guid)
        if order is None:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Order does not exist",
                data=None
            )

        reference = f'form-{order.file_to}'

        if order.is_received:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Order is already processed",
                data=None
            )
        if inputs.status == 'rejected':
            if inputs.order_guids is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="You must specify at least one order item",
                    data=None
                )
            if len(inputs.order_guids) == 0:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="No any order item provided",
                    data=None
                )
            medications = []
            for item in inputs.order_guids:
                order_item = await PatientVisitingOrderItemsBase.get(item)
                if order_item is None:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Selected Order item does not exist",
                    )
                inventory = await InventoryBase.get(order_item.reference)
                # if inventory is None:
                #     return Response(
                #         status=False,
                #         code=ResponseCode.BAD_REQUEST,
                #         message=f"Inventory not found for reference {order_item.reference}",
                #         data=None
                #     )
                medications.append(inventory.guid)
                await PatientVisitingOrderItemsBase.delete(order_item, info)
                insurance = await InsuranceMedicineBase.is_exist({'insurance_id': order.visiting.insurance.id, 'inventory_id': inventory.id})
                insurance_coverage = insurance.price if insurance else 0
                discount = 0
                insurance_coverage *= order_item.quantity
                if insurance_coverage > order_item.price:
                    insurance_coverage = order_item.price
                    discount = 0
                else:
                    if insurance_coverage != 0:
                        discount = order_item.price - insurance_coverage

                current_discount = order.discount - order_item.discount
                current_inv_amount = order.amount - order_item.total_amount
                current_inv_inc = order.insurance_coverage - insurance_coverage
                update_data = {
                    'amount': current_inv_amount,
                    'discount': current_discount - discount,
                    'insurance_coverage': current_inv_inc + insurance_coverage,
                }
                await PatientVisitingOrderBase.update(order, update_data, info)
            for item in medications:
                inventory = await InventoryBase.get(item)
                if inventory:
                    medication = await PatientVisitingMedicationBase.is_exist({'inventory_id': inventory.id, 'visiting_id': order.patient_visiting_id, 'status': False})
                    if medication:
                        await PatientVisitingMedicationBase.delete(medication, info)
            file_to = 'rch-medication' if order.file_to == 'clinic' else 'opd-doctor'
        else:
            campus = info.context.user.campus
            zone = await DispensingZoneBase.is_exist(
                {"campus_guid": campus, "name": 'pharmacy' if not rch_usage else 'clinic'})

            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Dispensing Zone not defined",
                    data=None)

            for item in order.order_items:
                inventory = await InventoryBase.is_exist({"name": item.name})
                if inventory:
                    stock = await DispensingZoneStockBase.is_exist({'dispensing_zone_id': zone.id, 'inventory_id': inventory.id})
                    if stock:
                        if stock.balance < item.quantity:
                            return Response(
                                status=True,
                                code=ResponseCode.BAD_REQUEST,
                                message=f"Insufficient stock for {item.name}. Stock Available: {stock.balance}, Dosage Required: {item.quantity}. PLEASE CONCERT DOCTOR OR EDIT DOSAGE QUANTITY OR MAKE ORDER FROM STORE",
                                data=None
                            )
                else:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"No inventory found",
                        data=None
                    )

            file_to = 'rch-medication' if order.file_to == 'clinic' else order.file_to
            inv = InvoiceInput(**{
                'name': 'Pharmacy' if order.file_to == 'pharmacy' else 'RCH',
                'number': await generate_serial_number('invoice'),
                'patient_visiting_id': order.patient_visiting_id,
                'amount': order.amount,
                'insurance_coverage': order.insurance_coverage,
                'discount': order.discount,
                'file_to': 'rch-medication' if order.file_to == 'clinic' else order.file_to,
            })
            check_balance = order.amount - (order.insurance_coverage + order.discount)
            if check_balance > 0:
                file_to = 'accountant'
            save_inv = await InvoiceBase.save_records([inv], info)
            if save_inv:
                reference = save_inv.guid
                inv_items = []
                for item in order.order_items:
                    inv_items.append(InvoiceItemInput(**{
                        'invoice_id': save_inv.id,
                        'name': item.name,
                        'reference': item.reference,
                        'quantity': item.quantity,
                        'price': item.price,
                        'discount': item.discount,
                        'insurance_coverage': item.insurance_cover,
                        'total_amount': item.total_amount,
                    }))
                    if file_to != 'accountant':
                        await PatientVisitingMedicationBase.update_is_paid_medication(order.patient_visiting_id,
                                                                                      item.reference, info)
                await InvoiceItemBase.save_records(inv_items, info)
                if order.insurance_coverage > 0:
                    claim_data = InsuranceClaimInput(**{
                        'amount': order.insurance_coverage,
                        'invoice_id': save_inv.id,
                    })
                    await InsuranceClaimBase.save_records([claim_data], info)

        file_mov_data = PatientFileMovementIn(**{
            'campus_reference': info.context.user.campus,
            'file_from': 'Pharmacy' if order.file_to == 'pharmacy' else 'RCH',
            'reference': reference,
            'card_number': order.visiting.patient.card_number,
            'file_to': file_to,
            'visiting_id': order.patient_visiting_id,

        })
        file_mov = await PatientFileMovementBase.is_exist({'visiting_id': order.patient_visiting_id, 'reference': reference, 'file_to': file_to, 'is_received': False})
        if file_mov is None:
            await PatientFileMovementBase.save_records([file_mov_data], info)
        await WorkingPerformanceBase.register_working_performance(order.patient_visiting_id, info)
        if inputs.status == 'rejected':
            order_items = await PatientVisitingOrderItemsBase.is_exist({'order_id': order.id})
            if order_items is None:
                await PatientVisitingOrderBase.update(order,{'is_received': True}, info)
        else:
            await PatientVisitingOrderBase.update(order,{'is_received': True}, info)
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message=f"Patient Visiting Order {inputs.status} and file is sent to {file_to.upper()}",
            data=None
        )


