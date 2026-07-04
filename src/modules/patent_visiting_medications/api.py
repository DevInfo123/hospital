import asyncio
import random
from typing import List, Optional

import strawberry

from src.helpers.others import get_previous_date_by_days, format_datetime_to_date
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.dosages.services import DosageBase
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.modules.insurance_claims.services import InsuranceClaimBase
from src.modules.insurance_medicines.services import InsuranceMedicineBase
from src.modules.insurance_tests.services import InsuranceTestBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_order_distributions.services import InventoryOrderDistributionBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.modules.invoice_items.services import InvoiceItemBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.services import InvoiceBase
from src.modules.medication_materials.services import MedicationMaterialBase
from src.modules.patent_visiting_medications.inputs import PatientVisitingMedicationInput, \
    UpdatePatientVisitingMedicationIn, PatientVisitingMedicationIn, UpdatePatientVisitingMedicationStatusIn
from src.modules.patent_visiting_medications.services import PatientVisitingMedicationBase
from src.modules.patent_visiting_medications.types import PatientVisitingMedicationNode
from src.modules.patient_file_movements.inputs import PatientFileMovementIn, FileMovementUpdateStatusIn
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visiting_orders.inputs import PatientVisitingOrderItemInput, PatientVisitingOrderIn
from src.modules.patient_visiting_orders.services import PatientVisitingOrderBase, PatientVisitingOrderItemsBase
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PatientVisitingMedicationQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_VISITING_MEDICATIONS'])])
    async def get_visiting_medications(self, visiting_guid: str, info: Info, for_dispensing: Optional[bool] = False, rch_usage: Optional[bool] = False) -> Response[List[PatientVisitingMedicationNode]]:
        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if visiting is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting is not Valid",
                    data=None)
            query = {'visiting_id': visiting.id}
            if for_dispensing:
                query.update({'status': False, 'is_paid': True})
            result = await PatientVisitingMedicationBase.is_exist(query=query, return_one=False,
                                                                  with_creator=True, with_updater=True)

            campus = info.context.user.campus
            zone = await DispensingZoneBase.is_exist({"campus_guid": campus, "name": 'pharmacy' if not rch_usage else 'clinic'})
            if result:
                for rec in result:
                    stock = await DispensingZoneStockBase.is_exist({"dispensing_zone_id": zone.id,
                                                                    "inventory_id": rec.inventory_id})

                    rec.balance = 0
                    if stock:
                        rec.balance = stock.balance
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_VISITING_MEDICATION'])])
    async def get_visiting_medication(self, guid: str) -> Response[PatientVisitingMedicationNode]:
        try:
            data = await PatientVisitingMedicationBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class PatientVisitingMedicationMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_VISITING_MEDICATION'])])
    async def register_visiting_medication(self, inputs: PatientVisitingMedicationInput, info: Info) -> Response[None]:
        try:
            c_input = inputs.__dict__
            # check campus
            visiting = await PatientVisitingBase.get(c_input['visiting_guid'])
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Visiting does not exist",
                    data=None)
            # file_mov = await PatientFileMovementBase.is_exist({'visiting_id': visiting.id,
            #                                                    'file_to': 'pharmacy', 'is_received': False})
            # if file_mov:
            #     return Response(status=False, code=ResponseCode.BAD_REQUEST,
            #                     message={f"There is still unprocessed test results to {group.file_to}"}, data=None)

            if len(inputs.items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select even one item", data=None)
            invoice_item_data = []
            test_item_data = []
            for item in inputs.items:
                stock = await DispensingZoneStockBase.get(item.stock_guid)
                # Check inventory
                if stock is None:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of Stock missing in stock", data=None)

                dosage = await DosageBase.get(item.dosage_guid)
                if dosage is None:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Some of Dosage missing", data=None)

                # Check lab test insurance
                insurance = await InsuranceMedicineBase.is_exist(
                    {'insurance_id': visiting.insurance.id, 'inventory_id': stock.inventory_id})
                insurance_coverage = insurance.price if insurance else 0
                insurance_max_quantity = 0
                if insurance:
                    insurance_max_quantity = insurance.max_quantity if insurance.max_quantity else 0
                discount = 0
               # if dosage.quantity > stock.balance:
               #     return Response(
               #         status=False,
               #         code=ResponseCode.BAD_REQUEST,
               #         message=f"There is only {stock.balance} {stock.inventory.measure_unit.name} of {stock.inventory.name}"
               #                 f" but {dosage.name} dosage need {dosage.quantity} {stock.inventory.measure_unit.name}",
               #         data=None)
                costs = await InventoryOrderDistributionBase.get_inventory_distribution(stock.inventory_id,
                                                                                        stock.dispensing_zone_id)
                if costs:
                    pricing = costs[0]
                    cost = pricing.distribution_item.selling_price
                else:
                    costs = await InventoryOrderDistributionBase.get_inventory_price(stock.inventory_id)
                    if costs:
                        pricing = costs[0]
                        cost = pricing.selling_price
                    else:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                        message=f"There is no any pricing for {stock.inventory.name}", data=None)
                provided_quantity = 0
                check_test = await PatientVisitingMedicationBase.is_exist({'visiting_id': visiting.id, 'inventory_id': stock.inventory_id}, False)
                if check_test:
                    for check in check_test:
                        if not check.status:
                            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                            message=f"{stock.inventory.name} Already added in medication, please contact the pharmacist to reject pending request or dispense it if already accepted it",
                                            data=None)
                        else:
                            if check.quantity > 0:
                                provided_quantity += check.quantity
                            else:
                                provided_quantity += dosage.quantity
                price = cost * dosage.quantity
                if insurance_max_quantity > 0:
                    if dosage.quantity > insurance_max_quantity:
                        insurance_coverage *= insurance_max_quantity
                    else:
                        insurance_coverage *= dosage.quantity
                    if provided_quantity > 0:
                        if provided_quantity >= insurance_max_quantity:
                            insurance_coverage = 0
                    if insurance_coverage > price:
                        insurance_coverage = price
                        discount = 0
                    else:
                        if insurance_coverage != 0:
                            if dosage.quantity >= insurance_max_quantity:
                                discount = (cost - insurance.price) * insurance_max_quantity
                            else:
                                discount = 0
                else:
                    insurance_coverage *= dosage.quantity
                    if insurance_coverage > price:
                        insurance_coverage = price
                        discount = 0
                    else:
                        if insurance_coverage != 0:
                            discount = price - insurance_coverage
                invoice_item_data.append({
                    'name': stock.inventory.name,
                    'quantity': dosage.quantity,
                    'price': cost,
                    'total': price,
                    'guid': stock.inventory.guid,
                    'discount': discount,
                    'insurance_coverage': insurance_coverage,
                })
                if insurance:
                    if insurance.next_due_days > 0:
                        # Check if there is any
                        check_insurance_visiting = await PatientVisitingMedicationBase.check_patient_medication_within(
                            get_previous_date_by_days(insurance.next_due_days), visiting, stock.inventory_id)
                        if check_insurance_visiting:
                            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                            message=f"{stock.inventory.name} Rejected from {visiting.insurance.code} insurance "
                                                    f"due to the policy of {insurance.next_due_days} "
                                                    f"days after visiting, Where last visiting was "
                                                    f"{format_datetime_to_date(check_insurance_visiting.created_at)}",
                                            data=None)
                test_item_data.append(PatientVisitingMedicationIn(**{
                    'visiting_id': visiting.id,
                    'dosage_id': dosage.id,
                    'inventory_id': stock.inventory_id,
                    'balance_dispensed': dosage.quantity,
                    'campus_reference': info.context.user.campus,
                }))
            # Generate Invoice and Claims
            discount = 0
            insurance_coverage = 0
            total_bill = 0
            for item in invoice_item_data:
                total_bill += item['total']
                discount += item['discount']
                insurance_coverage += item['insurance_coverage']

            check_existing_inv = await PatientVisitingOrderBase.is_exist(
                {'patient_visiting_id': visiting.id, 'name': 'RCH' if inputs.rch_usage else 'Pharmacy', 'is_received': False})
            if not check_existing_inv:
                inv = PatientVisitingOrderIn(**{
                    'name': 'RCH' if inputs.rch_usage else 'Pharmacy',
                    'number': await generate_serial_number('order'),
                    'patient_visiting_id': visiting.id,
                    'amount': total_bill,
                    'insurance_coverage': insurance_coverage,
                    'discount': discount,
                    'card_number': visiting.patient.card_number,
                    'file_to': 'clinic' if inputs.rch_usage else 'pharmacy',
                })
                save_inv = await PatientVisitingOrderBase.save_records([inv], info)
            else:
                update_inv = {
                    'amount': total_bill + check_existing_inv.amount,
                    'insurance_coverage': insurance_coverage + check_existing_inv.insurance_coverage,
                    'discount': discount + check_existing_inv.discount,
                    'is_full_paid': False
                }
                save_inv = await PatientVisitingOrderBase.update(check_existing_inv, update_inv, info)
            if save_inv:
                inv_items = []
                for item in invoice_item_data:
                    inv_items.append(PatientVisitingOrderItemInput(**{
                        'order_id': save_inv.id,
                        'name': item['name'],
                        'reference': item['guid'],
                        'quantity': item['quantity'],
                        'price': item['price'],
                        'discount': item['discount'],
                        'insurance_cover': item['insurance_coverage'],
                        'total_amount': item['total'],
                    }))
                await PatientVisitingOrderItemsBase.save_records(inv_items, info)
            await PatientVisitingMedicationBase.save_records(test_item_data, info)

            if not inputs.rch_usage:
                file_mov = await PatientFileMovementBase.is_exist({'visiting_id': visiting.id,
                                                                   'file_to': 'opd-doctor', 'is_received': False})
                if file_mov:
                    update = FileMovementUpdateStatusIn(**{
                        'guid': file_mov.guid,
                        'is_received': True
                    })
                    await PatientFileMovementBase.save_records([update], info)
            file_to = 'RCH' if inputs.rch_usage else 'Pharmacy'
            file_to = file_to.upper().replace('-', '')
            await WorkingPerformanceBase.register_working_performance(visiting.id, info)
            return Response(status=True, code=ResponseCode.SUCCESS,
                            message=f"Medication record is sent to {file_to}", data=None)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSE_MEDICATION'])])
    async def dispense_medication(self, inputs: UpdatePatientVisitingMedicationIn, info: Info) -> Response[None]:
        try:
            used_material = []
            update_records = []
            send_dispensing_data = []
            if len(inputs.guid) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Select at least one medication", data=None)
            reference = None
            for guid in inputs.guid:
                medication = await PatientVisitingMedicationBase.get(guid)
                if not medication:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Medication not found",
                        data=None)
                if medication.status:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"{medication.medicine.name}  already dispensed",
                        data=None)

                if not reference:
                    reference = medication.visiting.patient.card_number
                quantity = medication.dosage.quantity
                if medication.quantity and medication.quantity > 0:
                    quantity = medication.quantity
                used_material.append({
                    'inventory_id': medication.inventory_id,
                    'quantity':  quantity,
                    'name': medication.medicine.name,
                    'is_submitted': medication.status,
                })
                update_records.append(UpdatePatientVisitingMedicationStatusIn(**{
                    'guid': guid,
                    'status': True
                }))
                # check material used
                material_used = await MedicationMaterialBase.is_exist({'inventory_id': medication.inventory_id}, False)
                if material_used:
                    for material in material_used:
                        used_material.append({
                            'inventory_id': material.material_id,
                            'quantity': medication.dosage.quantity * material.quantity,
                            'name': material.material.name,
                            'is_submitted': medication.status,
                        })
                # print(used_material)
                # other_tests = await PatientVisitingMedicationBase.is_exist({"visiting_id": test.visiting_id}, False)
                # if len(other_tests) > 1:
                #     number_of_blood_test = sum(1 for item in other_tests if item.medication.is_blood_test)
                #     if number_of_blood_test > 1 and not has_high_blood_requirement:
                #         has_high_blood_requirement = any(item.medication.require_high_blood for item in other_tests)
                #     for other_test in other_tests:
                #         other_test_inventories = await LabTestInventoryBase.is_exist({"medication_id": other_test.medication_id}, False)
                #         if other_test_inventories:
                #             for ot_inv in other_test_inventories:
                #                 if number_of_blood_test > 1:
                #                     if has_high_blood_requirement and other_test.medication.is_blood_test:
                #                         # Check there is any similar materia used
                #                         material_used = await LabTestInventoryWithSameUsageBase.is_exist({
                #                             "same_inventory_id": ot_inv.inventory_id})
                #                         if material_used:
                #                             ot_inv.inventory = material_used.priority_inventory
                #                             ot_inv.inventory_id = material_used.priority_inventory_id
                #
                #                 existing_item = next(
                #                     (item for item in used_material if item['inventory_id'] == ot_inv.inventory_id),
                #                     None)
                #                 if existing_item is None:
                #                     if not ot_inv.inventory.is_reusable:
                #                         used_material.append({
                #                             'inventory_id': ot_inv.inventory_id,
                #                             'quantity': ot_inv.quantity,
                #                             'reusable': ot_inv.inventory.is_reusable,
                #                             'name': ot_inv.inventory.name,
                #                             'is_submitted': other_test.status
                #                         })
                #                 else:
                #                     if other_test.status and not existing_item['is_submitted']:
                #                         existing_item['is_submitted'] = other_test.status
                # else:
                #     test_inventories = await LabTestInventoryBase.is_exist({"medication_id": test.medication_id}, False)
                #     if not test_inventories:
                #         return Response(
                #             status=False,
                #             code=ResponseCode.BAD_REQUEST,
                #             message="Test have no any used material, Please you must set material to be used when "
                #                     "conducting this test",
                #             data=None)
                #
                #     for ot_inv in test_inventories:
                #         if not ot_inv.inventory.is_reusable:
                #             used_material.append({
                #                 'inventory_id': ot_inv.inventory_id,
                #                 'quantity': ot_inv.quantity,
                #                 'name': ot_inv.inventory.name,
                #                 'is_submitted': test.status,
                #             })

            # check material in laboratory dispensing zone
            campus = info.context.user.campus
            zone = await DispensingZoneBase.is_exist({"campus_guid": campus, "name": 'pharmacy' if not inputs.rch_usage else 'clinic'})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"There is no {'Pharmacy' if not inputs.rch_usage else 'RCH'} dispensing zone in your camps",
                    data=None)
            if used_material:
                for material in used_material:
                    stock = await DispensingZoneStockBase.is_exist({"dispensing_zone_id": zone.id,
                                                                    "inventory_id": material['inventory_id']})
                    if not stock:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"There is no any {material['name']} in pharmacy dispensing zone",
                            data=None)
                    if stock.balance < material['quantity']:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"There is only {stock.balance} of {material['name']} "
                                    f"in {'Pharmacy' if not inputs.rch_usage else 'RCH'} dispensing zone, but {material['quantity']} needed",
                            data=None)
                data = [item for item in used_material if not item['is_submitted']]
                if data:
                    send_dispensing_data.append(data)
            await PatientVisitingMedicationBase.save_records(update_records, info)
            if send_dispensing_data:
                send_dispensing_data = send_dispensing_data[0]
                dispensing_data = {
                    'reference': reference,
                    'user': info.context.user.id,
                    'description': 'Item Dispensed',
                    'type': 'D',
                    'dispensing_zone_guid': zone.guid,
                    'data': send_dispensing_data
                }
                asyncio.create_task(DispensingZoneStockBase.receive_rabbitmq_inventory_dispensing(dispensing_data))
            pending_medication = await PatientVisitingMedicationBase.check_pending_visiting_medications(medication.visiting_id)
            if not pending_medication:
                file_mov = await PatientFileMovementBase.is_exist({'visiting_id': medication.visiting_id,
                                                                   'file_to': 'pharmacy' if not inputs.rch_usage else 'rch-medication', 'is_received': False})
                if file_mov:
                    update = FileMovementUpdateStatusIn(**{
                        'guid': file_mov.guid,
                        'is_received': True
                    })
                    await PatientFileMovementBase.save_records([update], info)
                    if not inputs.rch_usage:
                        await PatientVisitingBase.update(medication.visiting, {'discharge_status': True}, info)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Medication "
                                                                            "Provided to the user successful",
                            data=None)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_PATIENT_MEDICATION'])])
    async def delete_patient_medication(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PatientVisitingMedicationBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            if data.status:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Medication Already Dispensed to the Patient",
                    data=None
                )
            reference = data.medicine.guid
            inv_item = await InvoiceItemBase.get_invoice_item_by_reference(data.visiting_id, reference)
            if inv_item:                
                invoice = await InvoiceBase.is_exist({'id': inv_item.invoice_id})
                await InvoiceBase.update(invoice, {
                    "amount": invoice.amount - inv_item.total_amount,
                    "insurance_coverage": (invoice.insurance_coverage or 0) - (inv_item.insurance_coverage or 0),  
                    "discount": (invoice.discount or 0)- (inv_item.discount or 0),                              
                }, info)
                await InvoiceItemBase.delete(inv_item, info)

            # Check into orders
            order_item = await PatientVisitingOrderItemsBase.get_order_item_by_reference(data.visiting_id, reference)
            if order_item:
                order = await PatientVisitingOrderBase.is_exist({'id': order_item.order_id})
                await PatientVisitingOrderBase.update(order, {
                    "amount": order.amount - order_item.total_amount,
                    "insurance_coverage": (order.insurance_coverage or 0) - (order_item.insurance_cover or 0),
                    "discount": (order.discount or 0) - (order_item.discount or 0),                              
                }, info)
                await PatientVisitingOrderItemsBase.delete(order_item, info)

            await PatientVisitingMedicationBase.delete(data, info)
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
