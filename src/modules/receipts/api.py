import base64
from pathlib import Path
from typing import List

import pdfkit
import strawberry

from src.helpers.others import (
    to_dict,
    format_currency,
    get_jinja,
    convert_image_to_base64,
    format_date,
    is_zero,
)
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput, ReportInput
from src.helpers.strawberry_types import PaginationNode, CreatedBy
from src.modules.invoices.services import InvoiceBase
from src.modules.patent_visiting_medications.services import (
    PatientVisitingMedicationBase,
)
from src.modules.patient_file_movements.inputs import (
    FileMovementUpdateStatusIn,
    PatientFileMovementIn,
)
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.receipt_reconciliation_items.services import (
    ReceiptReconciliationItemBase,
)
from src.modules.receipts.input import ReceiptInput, ReceiptIn
from src.modules.receipts.services import ReceiptBase
from src.modules.receipts.type import ReceiptNode, CollectionNode
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number, get_redis_data
from src.setup.security import Info, UserAuthExtension
from src.modules.users.services import UserBase


@strawberry.type
class ReceiptQuery:
    @strawberry.field(extensions=[UserAuthExtension(["GET_RECEIPTS"])])
    async def get_receipts(
        self, pagination: PaginationInput, info: Info
    ) -> Response[PaginationNode[ReceiptNode]]:
        try:
            if pagination.filter is not None:
                if pagination.filter.key in ["created_by"]:
                    pagination.filter.value = info.context.user.id
            where_content = {"campus": info.context.user.campus}
            data = await ReceiptBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[ReceiptNode],
                search_columns={"number"},
                where_content=where_content,
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_RECEIPT"])])
    async def get_receipt(self, guid: str) -> Response[ReceiptNode]:
        try:
            data = ReceiptBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["PRINT_RECEIPT"])])
    async def print_receipt(self, guid: str) -> Response[ExportFile]:
        try:
            data = await ReceiptBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Receipt not found",
                    data=None,
                )
            receipt = to_dict(data)
            created_by = [data.created_by]
            users_list = await UserBase.get_users_by_ids(created_by)
            if users_list:
                receipt["cashier"] = users_list[0]
            env = get_jinja()
            template = env.get_template("receipt.html")
            rendered_html = template.render(data=receipt)
            # Use pdfkit to generate the PDF, writing to the BytesIO buffer
            pdf_data = pdfkit.from_string(
                rendered_html, False, options={"no-outline": None}
            )
            # Convert the PDF byte data to Base64 string
            base64_pdf = base64.b64encode(pdf_data).decode()
            # print(base64_pdf)
            file_name = f"receipt-{data.number}.pdf"
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=ExportFile(base64_data=base64_pdf, file_name=file_name),
            )
        except Exception as e:
            print(e)
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=None,
            )

    @strawberry.field(extensions=[UserAuthExtension(["GET_COLLECTION_REPORT"])])
    async def get_collection_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[List[CollectionNode]]:
        try:
            collection = await ReceiptBase.collection_report(
                inputs, info.context.user.id if inputs.my_report else None
            )
        except Exception as e:
            print(e)
            collection = None
        return Response(
            status=False,
            code=ResponseCode.SUCCESS,
            message="Successful",
            data=collection,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_UNRECONCILED_RECEIPTS"])])
    async def get_unreconciled_receipts(
        self, inputs: ReportInput, info: Info
    ) -> Response[List[ReceiptNode]]:
        try:
            collection = await ReceiptBase.unreconciled(
                inputs, info.context.user.campus
            )
            if collection:
                user_ids = {
                    getattr(item, "created_by", None)
                    for item in collection
                    if hasattr(item, "created_by") and item.created_by is not None
                }
                users_list = await UserBase.get_users_by_ids(list(user_ids))

                users_lookup = {user["id"]: user for user in users_list}
                for item in collection:
                    exists = await ReceiptReconciliationItemBase.is_exist(
                        {"receipt_id": item.id}
                    )
                    item.recon_status = True if exists else False
                    created_by_id = getattr(item, "created_by", None)
                    if created_by_id and created_by_id in users_lookup:
                        created_by_data = users_lookup[created_by_id]
                        if "id" in created_by_data:
                            del created_by_data["id"]
                        item.creator = CreatedBy(**created_by_data)
        except Exception as e:
            print(e)
            collection = None
        return Response(
            status=False,
            code=ResponseCode.SUCCESS,
            message="Successful",
            data=collection,
        )

    @strawberry.field(extensions=[UserAuthExtension(["PRINT_COLLECTION_REPORT"])])
    async def print_collection_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = f"{info.context.user.full_name if inputs.my_report else ''} "
            if inputs.campus is not None:
                campus = await get_redis_data("campuses", inputs.campus)
                if campus:
                    title = f"{title} {campus['name']} "
            else:
                title = f"{title} Overall "
            title = f"{title} Collection Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            collection = await ReceiptBase.collection_report(
                inputs, info.context.user.id if inputs.my_report else None
            )
            if collection:
                data = to_dict(collection)
                env = get_jinja()
                template = env.get_template("reports/collection.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(
                    rendered_html, False, options={"no-outline": None}
                )
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report.pdf"
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved Successfully",
                    data=ExportFile(base64_data=base64_pdf, file_name=file_name),
                )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None,
        )

    @strawberry.field(extensions=[UserAuthExtension(["PRINT_COLLECTION_REPORT"])])
    async def print_collection_report_schedule(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            if not inputs.filter or inputs.filter.key != "name":
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Name is not defined",
                    data=None,
                )
            title = f"{info.context.user.full_name if inputs.my_report else ''} "
            if inputs.campus is not None:
                campus = await get_redis_data("campuses", inputs.campus)
                if campus:
                    title = f"{title} {campus['name']} "

            title = (
                f" {title} {inputs.filter.value} "
                f"Overall Collection Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            )
            collection = await ReceiptBase.collection_report_schedule(
                inputs, info.context.user.id if inputs.my_report else None
            )
            if collection:
                data = to_dict(collection)
                env = get_jinja()
                template = env.get_template("reports/collection-schedule.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(
                    rendered_html, False, options={"no-outline": None}
                )
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report Schedule.pdf"
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved Successfully",
                    data=ExportFile(base64_data=base64_pdf, file_name=file_name),
                )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None,
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["PRINT_RECEIPT_COLLECTION_REPORT"])]
    )
    async def print_receipt_collection(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = ""
            if inputs.campus is not None:
                campus = await get_redis_data("campuses", inputs.campus)
                if campus:
                    title = f"{title} {campus['name']} "
            else:
                inputs.campus = info.context.user.campus
                campus = await get_redis_data("campuses", info.context.user.campus)
                if campus:
                    title = f"{campus['name']} Campus "
            title = f"{title} Collection Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            collection = await ReceiptBase.collected_receipts(inputs)
            if collection:
                user_ids = {
                    getattr(item, "created_by", None)
                    for item in collection
                    if hasattr(item, "created_by") and item.created_by is not None
                }
                users_list = await UserBase.get_users_by_ids(list(user_ids))
                data = to_dict(collection)
                users_lookup = {user["id"]: user for user in users_list}
                for item in data:
                    created_by_id = item["created_by"]
                    if created_by_id and created_by_id in users_lookup:
                        created_by_data = users_lookup[created_by_id]
                        item["cashier"] = (
                            f"{created_by_data['first_name']} {created_by_data['last_name']}"
                        )
                    else:
                        item["cashier"] = ""
                env = get_jinja()
                template = env.get_template("reports/receipt-collection.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(
                    rendered_html, False, options={"no-outline": None}
                )
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report.pdf"
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved Successfully",
                    data=ExportFile(base64_data=base64_pdf, file_name=file_name),
                )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None,
        )


@strawberry.type
class ReceiptMutation:
    @strawberry.field(extensions=[UserAuthExtension(["REGISTER_RECEIPT"])])
    async def register_receipt(
        self, inputs: ReceiptInput, info: Info
    ) -> Response[ReceiptNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            invoice = await InvoiceBase.get(c_input["invoice_guid"])
            if not invoice:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Invoice does not exist",
                    data=None,
                )

            # invoice information
            invoice_amount_due = invoice.amount - (
                invoice.amount_paid + invoice.insurance_coverage + invoice.discount
            )
            if is_zero(invoice_amount_due):
                file_mov = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": invoice.patient_visiting_id,
                        "reference": invoice.guid,
                        "is_received": False,
                    }
                )
                if file_mov is None:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"File does not exist, So you can not forward it",
                        data=None,
                    )

                update = FileMovementUpdateStatusIn(
                    **{"guid": file_mov.guid, "is_received": True}
                )
                await PatientFileMovementBase.save_records([update], info)
                file_mov_data = PatientFileMovementIn(
                    **{
                        "campus_reference": info.context.user.campus,
                        "file_from": "Accountant",
                        "file_to": invoice.file_to,
                        "reference": "Accountant",
                        "card_number": invoice.visiting.patient.card_number,
                        "visiting_id": invoice.patient_visiting_id,
                    }
                )

                await PatientFileMovementBase.save_records([file_mov_data], info)
                if invoice.file_to in ["pharmacy", "rch-medication"]:
                    for item in invoice.invoice_items:
                        await PatientVisitingMedicationBase.update_is_paid_medication(
                            invoice.patient_visiting_id, item.reference, info
                        )
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Invoice have already paid, But the file is forwarded to {invoice.file_to.replace('-', ' ').upper()}",
                    data=None,
                )
            if inputs.amount < 1:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Minimum receipt amount is 1",
                    data=None,
                )

            if inputs.amount > invoice_amount_due:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{format_currency(invoice_amount_due)} "
                    f"is the maximum amount that should be paid",
                    data=None,
                )
            c_input["invoice_id"] = invoice.id
            del c_input["invoice_guid"]
            c_input["number"] = await generate_serial_number("receipt")
            c_input["campus"] = info.context.user.campus
            save_data = ReceiptIn(**c_input)
            register = await ReceiptBase.save_records([save_data], info, {"number"})
            if register:
                update_invoice = {"amount_paid": invoice.amount_paid + inputs.amount}
                save_inv = await InvoiceBase.update(invoice, update_invoice, info)
                if invoice_amount_due == inputs.amount:
                    file_mov = await PatientFileMovementBase.is_exist(
                        {
                            "visiting_id": invoice.patient_visiting_id,
                            "reference": invoice.guid,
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
                            "file_from": "Accountant",
                            "file_to": invoice.file_to,
                            "reference": "Accountant",
                            "card_number": invoice.visiting.patient.card_number,
                            "visiting_id": invoice.patient_visiting_id,
                        }
                    )
                    await PatientFileMovementBase.save_records([file_mov_data], info)
                    await InvoiceBase.update(save_inv, {"is_full_paid": True}, info)
                    if invoice.file_to in ["pharmacy", "rch-medication"]:
                        for item in invoice.invoice_items:
                            await PatientVisitingMedicationBase.update_is_paid_medication(
                                invoice.patient_visiting_id, item.reference, info
                            )

                    await WorkingPerformanceBase.register_working_performance(
                        invoice.patient_visiting_id, info
                    )
                    sms = f"Payment made with receipt# {register.number}, and {invoice.visiting.patient.card_number} Card is forwarded to {invoice.file_to.replace('-', ' ').upper()}"
                else:
                    sms = (
                        f"{invoice.visiting.patient.card_number} still have the amount due of "
                        f"Payment made with receipt# {register.number}, but "
                        f"{format_currency(invoice_amount_due - inputs.amount)} the file can not be forwarded"
                    )
                receipt = await ReceiptBase.get(register.guid)
                return Response(
                    status=True, code=ResponseCode.SUCCESS, message=sms, data=receipt
                )

        except Exception as e:
            print(e)
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="Failed to save receipt",
            data=None,
        )
