import asyncio
from typing import List, Optional
import strawberry

from src.helpers.others import (
    get_previous_date_by_days,
    format_date,
    format_datetime_to_date,
    is_zero,
)
from src.helpers.response import Response, ResponseCode
from src.modules.diseases.services import DiseaseBase
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.modules.insurance_claims.services import InsuranceClaimBase
from src.modules.insurance_tests.services import InsuranceTestBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.modules.invoice_items.services import InvoiceItemBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.services import InvoiceBase
from src.modules.lab_test_groups.services import LabTestGroupBase
from src.modules.lab_test_inventories.services import LabTestInventoryBase
from src.modules.lab_test_inventory_with_same_usage.services import (
    LabTestInventoryWithSameUsageBase,
)
from src.modules.lab_tests.services import LabTestBase
from src.modules.patent_visiting_lab_tests.inputs import (
    PatientVisitingLabTestInput,
    PatientVisitingLabTestIn,
    UpdateLabTestResultInput,
)
from src.modules.patent_visiting_lab_tests.services import PatientVisitingLabTestBase
from src.modules.patent_visiting_lab_tests.types import PatientVisitingLabTestNode
from src.modules.patient_file_movements.inputs import (
    PatientFileMovementIn,
    FileMovementUpdateStatusIn,
)
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PatientVisitingLabTestQuery:
    # extensions=[UserAuthExtension(['GET_VISITING_LAB_TESTS'])]
    @strawberry.field()
    async def get_visiting_lab_tests(
        self,
        visiting_guid: str,
        rch_usage: Optional[bool] = None,
        office: Optional[str] = None,
    ) -> Response[List[PatientVisitingLabTestNode]]:
        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if visiting is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting is not Valid",
                    data=None,
                )
            if rch_usage:
                result = await PatientVisitingLabTestBase.is_exist(
                    query={"visiting_id": visiting.id, "rch_usage": True},
                    return_one=False,
                    with_creator=True,
                    with_updater=True,
                )
            else:
                if office == "rch-lab-test":
                    result = await PatientVisitingLabTestBase.is_exist(
                        query={"visiting_id": visiting.id, "rch_usage": True},
                        return_one=False,
                        with_creator=True,
                        with_updater=True,
                    )
                    office = "laboratory"
                else:
                    if office:
                        result = await PatientVisitingLabTestBase.is_exist(
                            query={"visiting_id": visiting.id, "rch_usage": False},
                            return_one=False,
                            with_creator=True,
                            with_updater=True,
                        )
                    else:
                        result = await PatientVisitingLabTestBase.is_exist(
                            query={"visiting_id": visiting.id},
                            return_one=False,
                            with_creator=True,
                            with_updater=True,
                        )

                if office:
                    result = [
                        data
                        for data in result
                        if data.lab_test.group.file_to == office
                        and data.status == False
                    ]
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True, code=ResponseCode.SUCCESS, message="Successfully", data=result
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_VISITING_LAB_TEST"])])
    async def get_visiting_lab_test(
        self, guid: str
    ) -> Response[PatientVisitingLabTestNode]:
        try:
            data = await PatientVisitingLabTestBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True, code=ResponseCode.SUCCESS, message="Successfully", data=data
        )


@strawberry.type
class PatientVisitingLabTestMutation:
    @strawberry.field(extensions=[UserAuthExtension(["REGISTER_VISITING_LAB_TESTS"])])
    async def register_visiting_lab_test(
        self, inputs: PatientVisitingLabTestInput, info: Info
    ) -> Response[None]:
        try:
            c_input = inputs.__dict__

            # Validate visiting
            visiting = await PatientVisitingBase.get(c_input["visiting_guid"])
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting does not exist",
                    data=None,
                )

            # Validate group
            group = await LabTestGroupBase.get(c_input["lab_test_guid"])
            if not group:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Group does not exist",
                    data=None,
                )

            if len(inputs.items) == 0:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Select even one item",
                    data=None,
                )

            # Build invoice + test item lists
            invoice_item_data = []
            test_item_data = []

            for item in inputs.items:
                test = await LabTestBase.get(item)
                if test is None:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Some of items missing in lab test",
                        data=None,
                    )

                insurance = await InsuranceTestBase.is_exist(
                    {"insurance_id": visiting.insurance.id, "lab_test_id": test.id}
                )

                insurance_coverage = insurance.price if insurance else 0
                discount = 0

                if insurance_coverage > test.price:
                    insurance_coverage = test.price
                    discount = 0
                else:
                    if insurance_coverage != 0:
                        discount = test.price - insurance_coverage

                invoice_item_data.append(
                    {
                        "name": test.name,
                        "reference": test.guid,
                        "quantity": 1,
                        "price": test.price,
                        "guid": test.guid,
                        "discount": discount,
                        "insurance_coverage": insurance_coverage,
                    }
                )

                check_test = await PatientVisitingLabTestBase.is_exist(
                    {"visiting_id": visiting.id, "lab_test_id": test.id}
                )
                if check_test:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"{test.name} Already added in lab test",
                        data=None,
                    )

                if insurance and insurance.next_due_days > 0:
                    check_insurance_visiting = (
                        await PatientVisitingLabTestBase.check_patient_lab_test_within(
                            get_previous_date_by_days(insurance.next_due_days),
                            visiting,
                            test.id,
                        )
                    )
                    if check_insurance_visiting:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"{test.name} Rejected from {visiting.insurance.code} insurance "
                            f"due to the policy of {insurance.next_due_days} "
                            f"days after visiting, Where last visiting was "
                            f"{format_datetime_to_date(check_insurance_visiting.created_at)}",
                            data=None,
                        )

                test_item_data.append(
                    PatientVisitingLabTestIn(
                        **{
                            "campus_reference": info.context.user.campus,
                            "visiting_id": visiting.id,
                            "rch_usage": inputs.rch_usage,
                            "lab_test_id": test.id,
                        }
                    )
                )

            # Compute totals
            total_bill = sum(i["price"] for i in invoice_item_data)
            discount = sum(i["discount"] for i in invoice_item_data)
            insurance_coverage = sum(i["insurance_coverage"] for i in invoice_item_data)
            check_balance = total_bill - (insurance_coverage + discount)

            invoice_name = "RCH-LAB" if inputs.rch_usage else group.file_to
            final_destination = "rch-lab-test" if inputs.rch_usage else group.file_to
            file_to = "accountant" if check_balance > 0 else final_destination

            # --- Determine where the file physically is right now ---
            current_file_movement = await PatientFileMovementBase.is_exist(
                {
                    "visiting_id": visiting.id,
                    "is_received": False,
                }
            )

            if current_file_movement:
                if current_file_movement.file_to.lower() == "accountant":
                    # File is in transit to accountant — physically still at the sender
                    current_holder = current_file_movement.file_from
                else:
                    current_holder = current_file_movement.file_to
            else:
                current_holder = "OPD Doctor"

            # --- Invoice: create or update ---
            check_existing_inv = await InvoiceBase.is_exist(
                {
                    "patient_visiting_id": visiting.id,
                    "name": invoice_name,
                    "file_to": final_destination,
                }
            )

            save_file = True

            if check_existing_inv:
                pre_file_mov = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": visiting.id,
                        "file_to": "accountant",
                        "file_from": "OPD Doctor",
                        "is_received": False,
                    }
                )
                if not pre_file_mov:
                    if check_existing_inv.is_full_paid:
                        if file_to == "accountant":
                            pre_file_mov = await PatientFileMovementBase.is_exist(
                                {
                                    "visiting_id": visiting.id,
                                    "file_to": check_existing_inv.file_to,
                                    "is_received": False,
                                }
                            )
                            if pre_file_mov:
                                await PatientFileMovementBase.update(
                                    pre_file_mov,
                                    {"is_received": True, "is_deleted": True},
                                    info,
                                )
                        else:
                            save_file = False
                else:
                    save_file = False

            # --- Persist lab tests ---
            await PatientVisitingLabTestBase.save_records(test_item_data, info)

            # --- Persist invoice ---
            if not check_existing_inv:
                inv = InvoiceInput(
                    **{
                        "name": invoice_name,
                        "number": await generate_serial_number("invoice"),
                        "patient_visiting_id": visiting.id,
                        "amount": total_bill,
                        "insurance_coverage": insurance_coverage,
                        "discount": discount,
                        "file_to": final_destination,
                    }
                )
                save_inv = await InvoiceBase.save_records([inv], info)
            else:
                update_inv = {
                    "amount": total_bill + check_existing_inv.amount,
                    "insurance_coverage": insurance_coverage
                    + check_existing_inv.insurance_coverage,
                    "discount": discount + check_existing_inv.discount,
                    "is_full_paid": False,
                }
                save_inv = await InvoiceBase.update(
                    check_existing_inv, update_inv, info
                )

            # --- Invoice items + insurance claim ---
            if save_inv:
                inv_items = [
                    InvoiceItemInput(
                        **{
                            "invoice_id": save_inv.id,
                            "name": item["name"],
                            "reference": item["guid"],
                            "quantity": item["quantity"],
                            "price": item["price"],
                            "discount": item["discount"],
                            "insurance_coverage": item["insurance_coverage"],
                            "total_amount": item["quantity"] * item["price"],
                        }
                    )
                    for item in invoice_item_data
                ]
                await InvoiceItemBase.save_records(inv_items, info)

                if insurance_coverage > 0:
                    claim_data = InsuranceClaimInput(
                        **{
                            "amount": insurance_coverage,
                            "invoice_id": save_inv.id,
                        }
                    )
                    await InsuranceClaimBase.save_records([claim_data], info)

            # --- File movement ---
            # Only close the current movement if the file is at a clinical station
            # (i.e. NOT already heading to accountant). Each group invoice that
            # needs to go to accountant gets its own movement record.
            if (
                current_file_movement
                and current_file_movement.file_to.lower() != "accountant"
            ):
                update = FileMovementUpdateStatusIn(
                    **{
                        "guid": current_file_movement.guid,
                        "is_received": True,
                    }
                )
                await PatientFileMovementBase.save_records([update], info)

            # Duplicate guard:
            # - For accountant: guard per invoice guid so each group gets its own movement
            # - For clinical destination: guard per route (file_from → file_to)
            if file_to == "accountant":
                check_file = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": visiting.id,
                        "file_to": "accountant",
                        "reference": save_inv.guid,  # per invoice — allows multiple groups to accountant
                        "is_received": False,
                    }
                )
            else:
                check_file = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": visiting.id,
                        "file_to": final_destination,
                        "file_from": current_holder,
                        "is_received": False,
                    }
                )

            if not check_file:
                file_mov_data = PatientFileMovementIn(
                    **{
                        "campus_reference": info.context.user.campus,
                        "file_from": current_holder,
                        "card_number": visiting.patient.card_number,
                        "reference": save_inv.guid,
                        "file_to": file_to,
                        "visiting_id": visiting.id,
                    }
                )
                await PatientFileMovementBase.save_records([file_mov_data], info)

            await WorkingPerformanceBase.register_working_performance(visiting.id, info)

            display_destination = file_to.upper().replace("-", " ")
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message=f"Card record is sent to {display_destination}",
                data=None,
            )

        except Exception as e:
            print(e)
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )

    @strawberry.field(extensions=[UserAuthExtension(["UPDATE_LAB_TEST_RESULTS"])])
    async def update_lab_test_result(
        self, inputs: UpdateLabTestResultInput, info: Info
    ) -> Response[None]:
        try:
            test = await PatientVisitingLabTestBase.get(inputs.guid)
            if not test:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Test not found",
                    data=None,
                )
            if test.status:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="This test already submitted",
                    data=None,
                )

            rch_usage = test.rch_usage or False
            has_high_blood_requirement = test.lab_test.require_high_blood
            used_material = []
            any_submitted_result = False
            if inputs.status:
                tests = await PatientVisitingLabTestBase.is_exist(
                    {"visiting_id": test.visiting_id, "rch_usage": rch_usage}, False
                )
                other_tests = [
                    data
                    for data in tests
                    if data.lab_test.group_id == test.lab_test.group_id
                ]
                if len(other_tests) > 1:
                    number_of_blood_test = sum(
                        1 for item in other_tests if item.lab_test.is_blood_test
                    )
                    if number_of_blood_test > 1 and not has_high_blood_requirement:
                        has_high_blood_requirement = any(
                            item.lab_test.require_high_blood for item in other_tests
                        )
                    for other_test in other_tests:
                        if other_test.status:
                            any_submitted_result = True
                        other_test_inventories = await LabTestInventoryBase.is_exist(
                            {"lab_test_id": other_test.lab_test_id}, False
                        )
                        if other_test_inventories:
                            for ot_inv in other_test_inventories:
                                if number_of_blood_test > 1:
                                    if (
                                        has_high_blood_requirement
                                        and other_test.lab_test.is_blood_test
                                    ):
                                        # Check there is any similar materia used
                                        material_used = await LabTestInventoryWithSameUsageBase.is_exist(
                                            {"same_inventory_id": ot_inv.inventory_id}
                                        )
                                        if material_used:
                                            ot_inv.inventory = (
                                                material_used.priority_inventory
                                            )
                                            ot_inv.inventory_id = (
                                                material_used.priority_inventory_id
                                            )

                                existing_item = next(
                                    (
                                        item
                                        for item in used_material
                                        if item["inventory_id"] == ot_inv.inventory_id
                                    ),
                                    None,
                                )
                                if existing_item is None:
                                    if not ot_inv.inventory.is_reusable:
                                        used_material.append(
                                            {
                                                "inventory_id": ot_inv.inventory_id,
                                                "quantity": ot_inv.quantity,
                                                "reusable": ot_inv.inventory.is_reusable,
                                                "name": ot_inv.inventory.name,
                                                "is_submitted": other_test.status,
                                            }
                                        )
                                else:
                                    if ot_inv.inventory.used_once:
                                        existing_item["quantity"] += ot_inv.quantity
                                    if (
                                        other_test.status
                                        and not existing_item["is_submitted"]
                                    ):
                                        existing_item["is_submitted"] = (
                                            other_test.status
                                        )
                else:
                    test_inventories = await LabTestInventoryBase.is_exist(
                        {"lab_test_id": test.lab_test_id}, False
                    )
                    if test_inventories:
                        for ot_inv in test_inventories:
                            if not ot_inv.inventory.is_reusable:
                                used_material.append(
                                    {
                                        "inventory_id": ot_inv.inventory_id,
                                        "quantity": ot_inv.quantity,
                                        "name": ot_inv.inventory.name,
                                        "is_submitted": test.status,
                                    }
                                )

            # check material in laboratory dispensing zone
            submit_material_used = []
            campus = info.context.user.campus
            zone = await DispensingZoneBase.is_exist(
                {"campus_guid": campus, "name": "clinic" if rch_usage else "laboratory"}
            )
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"There is no {'RCH' if rch_usage else  'Laboratory'} dispensing zone in your campus",
                    data=None,
                )
            if used_material:
                for material in used_material:
                    stock = await DispensingZoneStockBase.is_exist(
                        {
                            "dispensing_zone_id": zone.id,
                            "inventory_id": material["inventory_id"],
                        }
                    )
                    if not stock:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"There is no any {material['name']} in {'RCH' if rch_usage else 'laboratory'} dispensing zone",
                            data=None,
                        )
                    if (
                        stock.balance < material["quantity"]
                        and not material["is_submitted"]
                        and not any_submitted_result
                    ):
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"There is only {stock.balance} of {material['name']} "
                            f"in {'RCH' if rch_usage else 'laboratory'} dispensing zone, but {material['quantity']} needed",
                            data=None,
                        )

                data = [item for item in used_material if not item["is_submitted"]]
                if data:
                    submit_material_used.append(data)
            await PatientVisitingLabTestBase.save_records([inputs], info)
            if submit_material_used and not any_submitted_result:
                submit_material_used = submit_material_used[0]
                send_dispensing_data = {
                    "reference": test.visiting.patient.card_number,
                    "user": info.context.user.id,
                    "description": "Item Dispensed",
                    "type": "D",
                    "dispensing_zone_guid": zone.guid,
                    "data": submit_material_used,
                }
                asyncio.create_task(
                    DispensingZoneStockBase.receive_rabbitmq_inventory_dispensing(send_dispensing_data)
                )

            await WorkingPerformanceBase.register_working_performance(
                test.visiting_id, info
            )
            pending_tests = (
                await PatientVisitingLabTestBase.check_pending_visiting_lab_tests(
                    test.visiting_id, test.lab_test.group_id, rch_usage
                )
            )

            visiting_service = test.visiting.service
            return_destination = visiting_service.file_to

            if not pending_tests:
                file_mov = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": test.visiting_id,
                        "file_to": (
                            "rch-lab-test" if rch_usage else test.lab_test.group.file_to
                        ),
                        "is_received": False,
                    }
                )
                if file_mov:
                    update = FileMovementUpdateStatusIn(
                        **{"guid": file_mov.guid, "is_received": True}
                    )
                    await PatientFileMovementBase.save_records([update], info)

                    file_mov_data = PatientFileMovementIn(
                        **{
                            "campus_reference": info.context.user.campus,
                            "file_from": file_mov.file_to,
                            "file_to": return_destination,
                            "card_number": test.visiting.patient.card_number,
                            "reference": test.lab_test.group.name,
                            "visiting_id": test.visiting_id,
                        }
                    )
                    await PatientFileMovementBase.save_records([file_mov_data], info)

                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message=f"{test.visiting.patient.card_number} file is sent back to {return_destination.upper()}",
                    data=None,
                )

        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Lab Test Result Saved successful",
            data=None,
        )

    @strawberry.field(extensions=[UserAuthExtension(["DELETE_VISITING_LAB_TEST"])])
    async def delete_visiting_lab_test(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PatientVisitingLabTestBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None,
                )
            if data.status or data.result is not None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Lab Test Already Taken to the Patient",
                    data=None,
                )
            reference = data.lab_test.guid
            inv_item = await InvoiceItemBase.get_invoice_item_by_reference(
                data.visiting_id, reference
            )
            if inv_item:
                invoice = await InvoiceBase.is_exist({"id": inv_item.invoice_id})
                inv_amount = invoice.amount - inv_item.total_amount
                await InvoiceBase.update(
                    invoice, {
                        "amount": invoice.amount - inv_item.total_amount,
                        "discount": (invoice.discount  or 0)- (inv_item.discount or 0),
                        "insurance_coverage": (invoice.insurance_coverage or 0) - (inv_item.insurance_coverage or 0),
                        }, info
                )
                await InvoiceItemBase.delete(inv_item, info)
                if is_zero(inv_amount):
                    file_mov = await PatientFileMovementBase.is_exist(
                        {
                            "visiting_id": data.visiting_id,
                            "reference": invoice.guid,
                            "is_received": False,
                        }
                    )
                    if file_mov:
                        update = FileMovementUpdateStatusIn(
                            **{"guid": file_mov.guid, "is_received": True}
                        )
                        await PatientFileMovementBase.save_records([update], info)
                        await InvoiceBase.delete(invoice, info)

            await PatientVisitingLabTestBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None,
        )
