import base64
from typing import List

import pdfkit
import strawberry

from src.helpers.others import to_dict, get_jinja, format_date
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput, ReportInput
from src.helpers.strawberry_types import PaginationNode
from src.models import PatientVisitingModel
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.modules.insurance_claims.services import InsuranceClaimBase
from src.modules.insurances.services import InsuranceBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.modules.invoice_items.services import InvoiceItemBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.services import InvoiceBase
from src.modules.patient_file_movements.inputs import (
    PatientFileMovementIn,
    FileMovementUpdateStatusIn,
)
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visiting_services.services import PatientVisitingServicesBase
from src.modules.patient_visitings.input import (
    PatientVisitingInput,
    PatientVisitingIn,
    PatientVisitingExemptionIn,
)
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.patient_visitings.type import (
    PatientVisitingNode,
    PatientVisitingInsuranceSummaryNode,
    PatientVisitingExemptionNode,
)
from src.modules.patients.services import PatientBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number, get_redis_data
from src.setup.security import Info, UserAuthExtension
from datetime import datetime, timedelta, timezone


@strawberry.type
class PatientVisitingQuery:
    @strawberry.field(extensions=[UserAuthExtension(["GET_VISITING_EXEMPTION"])])
    async def get_visiting_exemption(
        self, visiting_guid: str
    ) -> Response[List[PatientVisitingExemptionNode]]:
        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Patient Visiting",
                    data=None,
                )
            data = await PatientVisitingBase.is_exist(
                query={"guid": visiting.guid}, return_one=False, with_creator=True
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

    @strawberry.field(extensions=[UserAuthExtension(["GET_PATIENT_VISITING"])])
    async def get_patient_visiting(
        self, pagination: PaginationInput, info: Info
    ) -> Response[PaginationNode[PatientVisitingNode]]:
        try:
            where_content = {
                "campus_guid": info.context.user.campus,
                "discharge_status": False,
            }
            order_by_columns = [("id", "asc")]
            data = await PatientVisitingBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[PatientVisitingNode],
                search_columns={
                    "patient.first_name",
                    "patient.last_name",
                    "patient.card_number",
                    "patient.phone_number",
                },
                where_content=where_content,
                relationships_to_join=["patient"],
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_PATIENT_VISITING_HISTORY"])])
    async def get_patient_visiting_history(
        self, patient_guid: str
    ) -> Response[List[PatientVisitingNode]]:
        try:
            patient = await PatientBase.get(patient_guid)
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.NOT_FOUND,
                    message="Patient not found.",
                    data=None,
                )

            data = await PatientVisitingBase.is_exist(
                query={"patient_id": patient.id, "discharge_status": True},
                sort_by=("id", "desc"),
                return_one=False,
            )
            if data:
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved successful",
                    data=data,
                )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.NOT_FOUND,
            message="No Other visiting record found for patient.",
            data=None,
        )

    @strawberry.field(extensions=[UserAuthExtension(['ACTIVATE_PATIENT_VISITING'])])
    async def activate_patient_visiting(self, card_number: str, info: Info, from_history: bool = False) -> Response[PatientVisitingNode]:
        try:
            patient = await PatientBase.is_exist({'card_number': card_number})
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.NOT_FOUND,
                    message="Patient not found.",
                    data=None
                )
            data = await PatientVisitingBase.is_exist(query={'patient_id': patient.id, 'campus_guid': info.context.user.campus},
                                                         sort_by=("id", "desc"))
            # data = await PatientVisitingBase.is_exist(
            #     query={'patient_id': patient.id},
            #     sort_by=("id", "desc"))

            if data:
                # Make sure created_at is timezone-aware
                created_at = data.created_at
                if created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=timezone.utc)

                # Calculate time difference
                now = datetime.now(timezone.utc)
                diff = now - created_at

                if diff > timedelta(days=3) and not from_history:
                    created_at_readable = data.created_at.strftime("%b %d, %Y")  # Jul 29, 2025
                    return Response(
                        status=False,
                        code=ResponseCode.NOT_FOUND,
                        message=f"3 days have already passed since last visit on {created_at_readable}, Patient must start at RECEPTION",
                        data=None
                    )
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved successful",
                    data=data
                )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.NOT_FOUND,
            message="No visiting record found for patient.",
            data=None
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["GET_PATIENT_VISITING_INSURANCE_SUMMARY"])]
    )
    async def get_patient_visiting_insurance_summary(
        self, inputs: ReportInput, info: Info
    ) -> Response[List[PatientVisitingInsuranceSummaryNode]]:
        try:
            inputs.campus = info.context.user.campus
            patient_list = await PatientVisitingBase.patient_visiting_insurance_summary(
                inputs
            )
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=patient_list,
            )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None,
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["GET_PATIENT_VISITING_INSURANCE_SUMMARY"])]
    )
    async def print_patient_visiting_insurance_summary_schedule(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            if inputs.guid is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Please specify insurance",
                    data=None,
                )
            insurance = await InsuranceBase.get(inputs.guid)
            if insurance is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Insurance not found.",
                    data=None,
                )
            title = ""
            campus = await get_redis_data("campuses", info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} - {insurance.name} ({insurance.code}) Patient Visiting Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            patient_list = await PatientVisitingBase.patient_visiting_list(
                inputs, None, insurance.id
            )
            if patient_list:
                data = to_dict(patient_list)
                env = get_jinja()
                template = env.get_template("reports/patient-visiting.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(
                    rendered_html, False, options={"no-outline": None}
                )
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Patient Visiting Report.pdf"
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

    @strawberry.field(extensions=[UserAuthExtension(["PRINT_PATIENT_VISITING_REPORT"])])
    async def print_patient_visiting_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = ""
            campus = await get_redis_data("campuses", info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Patient Visiting Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            patient_list = await PatientVisitingBase.patient_visiting_list(inputs)
            if patient_list:
                data = to_dict(patient_list)
                env = get_jinja()
                template = env.get_template("reports/patient-visiting.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(
                    rendered_html, False, options={"no-outline": None}
                )
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Patient Visiting Report.pdf"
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
        extensions=[UserAuthExtension(["PRINT_PATIENT_VISITING_SUMMARY_REPORT"])]
    )
    async def print_patient_visiting_summary_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = ""
            campus = await get_redis_data("campuses", info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Patient Visiting Summary Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            new_visiting = await PatientVisitingBase.patient_visiting_summary(
                inputs, info.context.user.campus, True
            )
            inputs.end_date = inputs.end_date.strftime("%Y-%m-%d")
            inputs.start_date = inputs.start_date.strftime("%Y-%m-%d")
            other_visiting = await PatientVisitingBase.patient_visiting_summary(
                inputs, info.context.user.campus, False, True
            )
            inputs.end_date = inputs.end_date.strftime("%Y-%m-%d")
            inputs.start_date = inputs.start_date.strftime("%Y-%m-%d")
            repeat_visiting = await PatientVisitingBase.patient_visiting_summary(
                inputs, info.context.user.campus, False
            )
            inputs.end_date = inputs.end_date.strftime("%Y-%m-%d")
            inputs.start_date = inputs.start_date.strftime("%Y-%m-%d")
            disease_summary = await PatientVisitingBase.disease_summary(
                inputs, info.context.user.campus, "opd-doctor"
            )
            data = {
                "new_visiting": new_visiting,
                "repeat_visiting": repeat_visiting,
                "disease_summary": disease_summary,
                "other_visiting": other_visiting,
            }
            env = get_jinja()
            template = env.get_template("reports/patient-visiting-summary.html")

            rendered_html = template.render(data=data, title=title)
            # Use pdfkit to generate the PDF, writing to the BytesIO buffer
            pdf_data = pdfkit.from_string(
                rendered_html,
                False,
                options={
                    "no-outline": None,
                    "orientation": "Landscape",  # <-- This is the key!
                },
            )
            # Convert the PDF byte data to Base64 string
            base64_pdf = base64.b64encode(pdf_data).decode()
            file_name = f"Patient Visiting Report.pdf"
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


@strawberry.type
class PatientVisitingMutation:
    @strawberry.field(extensions=[UserAuthExtension(["REGISTER_PATIENT_VISITING"])])
    async def register_patient_visiting(
        self, inputs: PatientVisitingInput, info: Info
    ) -> Response[None]:
        another_campus = ""
        try:
            d_input = inputs.__dict__

            # get patient
            patient = await PatientBase.get(d_input["patient_guid"])
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient does not exist",
                    data=None,
                )

            # if await PatientVisitingBase.is_exist({'patient_id': patient.id, 'discharge_status': False, 'campus_guid': info.context.user.campus}):
            patient_visiting_data = await PatientVisitingBase.is_exist(
                {"patient_id": patient.id}
            )

            if patient_visiting_data is not None:
                if patient_visiting_data.campus_guid != info.context.user.campus:
                    campus_name = await get_redis_data(
                        "campuses", patient_visiting_data.campus_guid
                    )
                    another_campus = f"in {to_dict(campus_name['name'].upper())} CAMPUS"
                if await PatientVisitingBase.is_exist(
                    {"patient_id": patient.id, "discharge_status": False}
                ):
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Patient with card {patient.card_number}, is not Discharged or Patient Visiting is not Closed {another_campus}. Please Send the Patient to OPD-DOCTOR",
                        data=None,
                    )
            d_input["patient_id"] = patient.id
            del d_input["patient_guid"]
            service = await PatientVisitingServicesBase.get(d_input["service_guid"])
            if not service:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Insurance does not exist",
                    data=None,
                )
            d_input["service_id"] = service.id
            del d_input["service_guid"]
            insurance = await InsuranceBase.get(d_input["insurance_guid"])
            if not insurance:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Insurance does not exist",
                    data=None,
                )
            if insurance.require_card_number and inputs.card_number in ["", None]:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Insurance requires a card number",
                    data=None,
                )
            if insurance.require_reason and inputs.insurance_reason in ["", None]:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Please provide a reason for approval in {insurance.name.upper()} INSURANCE",
                    data=None,
                )
            if inputs.card_number:
                if len(inputs.card_number) < 10:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Invalid card number",
                        data=None,
                    )
            if inputs.insurance_reason:
                reason = inputs.insurance_reason.strip()
                if len(reason) < 5:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Reason Must be at least 5 characters",
                        data=None,
                    )
            d_input["insurance_id"] = insurance.id
            del d_input["insurance_guid"]
            d_input["campus_guid"] = info.context.user.campus
            visiting_status = await PatientVisitingBase.is_exist(
                {"patient_id": patient.id}
            )
            d_input["is_new_visiting"] = False if visiting_status else True
            insert_data = PatientVisitingIn(**d_input)

            fee = service.consultation_fee
            insurance_fee = insurance.consultation_fee
            discount = service.consultation_fee - insurance.consultation_fee

            # print(f"Fee: {fee}")
            # print(f"Insurance fee: {insurance_fee}")

            # return Response(status=True, code=ResponseCode.BAD_REQUEST, message="Failed to forward patient file",
            #                 data=None)

            register = await PatientVisitingBase.save_records([insert_data], info)
            if register:
                file_to = service.file_to
                file_to = (
                    "opd-nurse"
                    if file_to == "opd-doctor" or file_to == "ophthalmology"
                    else file_to
                )
                # generate invoice
                inv = InvoiceInput(
                    **{
                        "name": service.name,
                        "number": await generate_serial_number("invoice"),
                        "patient_visiting_id": register.id,
                        "amount": fee,
                        "insurance_coverage": insurance_fee if insurance_fee > 0 else 0,
                        "discount": discount if insurance_fee > 0 else 0,
                        "file_to": file_to,
                    }
                )
                save_inv = await InvoiceBase.save_records([inv], info)
                if save_inv:
                    invoice_item_data = {
                        "invoice_id": save_inv.id,
                        "name": service.name,
                        "reference": service.guid,
                        "quantity": 1,
                        "price": fee,
                        "total_amount": fee,
                    }
                    inv_item = InvoiceItemInput(**invoice_item_data)
                    await InvoiceItemBase.save_records([inv_item], info)
                    if insurance_fee > 0:
                        claim_data = InsuranceClaimInput(
                            **{
                                "amount": insurance_fee,
                                "invoice_id": save_inv.id,
                            }
                        )
                        await InsuranceClaimBase.save_records([claim_data], info)
                if insurance_fee == 0:
                    file_to = "accountant"

                if insurance.require_reason and inputs.insurance_reason:
                    file_to = "exemption-approval"
                # send file
                file_mov_data = PatientFileMovementIn(
                    **{
                        "campus_reference": info.context.user.campus,
                        "file_from": "Reception",
                        "file_to": file_to,
                        "reference": save_inv.guid,
                        "card_number": patient.card_number,
                        "visiting_id": register.id,
                    }
                )
                file_to = file_to.upper().replace("-", "")
                await PatientFileMovementBase.save_records([file_mov_data], info)
                await WorkingPerformanceBase.register_working_performance(
                    register.id, info
                )
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message=f"{patient.card_number} file is sent to {file_to}",
                    data=None,
                )

        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(f"error: {e}"),
                data=None,
            )
        return Response(
            status=True,
            code=ResponseCode.BAD_REQUEST,
            message="Failed to forward patient file",
            data=None,
        )

    @strawberry.field(extensions=[UserAuthExtension(["DISCHARGE_PATIENT_VISITING"])])
    async def discharge_patient_visiting(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PatientVisitingBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient visiting does not exist",
                )

            # get all visiting file movement
            file_movements = await PatientFileMovementBase.is_exist(
                {"visiting_id": data.id, "is_received": False}, False
            )
            if file_movements:
                for file in file_movements:
                    if file.file_to in [
                        "opd-nurse",
                        "opd-doctor",
                        "emergency",
                        "clinic",
                        "ophthalmology",
                        "exemption-approval",
                    ]:
                        await PatientFileMovementBase.update(
                            file, {"is_received": True}, info
                        )
            await PatientVisitingBase.update(data, {"discharge_status": True}, info)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Patient Discharged or Patient Visiting Closed Successfully",
            data=None,
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["APPROVAL_EXEMPTION_PATIENT_VISITING"])]
    )
    async def approval_exemption_patient_visiting(
        self, visiting_guid: str, info: Info
    ) -> Response[None]:
        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Exemption record does not exist",
                    data=None,
                )
            if visiting.service.file_to == "opd-nurse":
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Exemption approved (file already with OPD Nurse)",
                    data=None,
                )
            if visiting.insurance_reason_approved_at:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Exemption already approved",
                    data=None,
                )

            approved_by_name = (
                info.context.user.first_name + " " + info.context.user.last_name
            )
            values = PatientVisitingExemptionIn(
                guid=visiting_guid,
                insurance_reason_approved_by=approved_by_name,
                insurance_reason_approved_at=datetime.now(),
                insurance_reject_reason=None,
                insurance_reason_rejected_by=None,
                insurance_reason_rejected_at=None,
            )

            current_file = await PatientFileMovementBase.is_exist(
                {
                    "visiting_id": visiting.id,
                    "file_to": "exemption-approval",
                    "is_received": False,
                }
            )

            if not current_file:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="File does not exist with Exemption Approval",
                    data=None,
                )

            if current_file:
                update = FileMovementUpdateStatusIn(
                    guid=current_file.guid,
                    is_received=True,
                )
                await PatientFileMovementBase.save_records([update], info)

            await PatientVisitingBase.save_records([values], info)

            file_movement_exists = await PatientFileMovementBase.is_exist(
                {
                    "visiting_id": visiting.id,
                    "file_to": "opd-nurse",
                    "is_received": False,
                }
            )

            if not file_movement_exists:
                file_movement = PatientFileMovementIn(
                    campus_reference=info.context.user.campus,
                    file_from="Exemption Approval",
                    file_to="opd-nurse",
                    card_number=visiting.patient.card_number,
                    reference=visiting.guid,
                    visiting_id=visiting.id,
                )

                await PatientFileMovementBase.save_records([file_movement], info)

                await WorkingPerformanceBase.register_working_performance(
                    visiting.id, info
                )

        except Exception as e:
            print(e)
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Exemption Approved Successfully. File send to OPD-NURSE",
            data=None,
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["REJECTED_EXEMPTION_PATIENT_VISITING"])]
    )
    async def rejected_exemption_patient_visiting(
        self, visiting_guid: str, rejected_reason: str, info: Info
    ) -> Response[None]:
        try:
            visiting_data = await PatientVisitingBase.get(visiting_guid)
            if not visiting_data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Exemption record does not exist",
                    data=None,
                )
            if visiting_data.discharge_status:
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Patient already discharged or Patient Visiting closed",
                    data=None,
                )
            if visiting_data.insurance_reason_rejected_at:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Insurance exemption already rejected",
                    data=None,
                )

            rejected_by_name = (
                info.context.user.first_name + " " + info.context.user.last_name
            )
            values = {
                "guid": visiting_guid,
                "insurance_reason_approved_by": None,
                "insurance_reason_approved_at": None,
                "insurance_reject_reason": rejected_reason,
                "insurance_reason_rejected_by": rejected_by_name,
                "insurance_reason_rejected_at": datetime.now(),
            }

            data = [PatientVisitingExemptionIn(**values)]

            await PatientVisitingBase.save_records(data, info)

            # get all visiting file movement
            exemption_file_movements = await PatientFileMovementBase.is_exist(
                {"visiting_id": visiting_data.id, "is_received": False}, False
            )
            if exemption_file_movements:
                if exemption_file_movements:
                    for file in exemption_file_movements:
                        if file.file_to in [
                            "opd-nurse",
                            "opd-doctor",
                            "emergency",
                            "ophthalmology",
                            "clinic",
                            "exemption-approval",
                        ]:
                            await PatientFileMovementBase.update(
                                file, {"is_received": True}, info
                            )
                await PatientVisitingBase.update(
                    visiting_data, {"discharge_status": True}, info
                )

        except Exception as e:
            print(e)
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Exemption Rejected Successfully",
            data=None,
        )
