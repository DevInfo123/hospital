import base64

import pdfkit
import strawberry

from src.helpers.others import calculate_bmi, format_date, to_dict, get_jinja
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput, ReportInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.patient_file_movements.inputs import (
    PatientFileMovementIn,
    FileMovementUpdateStatusIn,
)
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visiting_clinical_notes.services import (
    PatientVisitingClinicalNoteBase,
)
from src.modules.patient_visiting_vital_signs.inputs import (
    PatientVisitingVitalSignInput,
    PatientVisitingVitalSignIn,
)
from src.modules.patient_visiting_vital_signs.services import (
    PatientVisitingVitalSignBase,
)
from src.modules.patient_visiting_vital_signs.types import PatientVisitingVitalSignNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import get_redis_data
from src.modules.users.services import UserBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class PatientVisitingVitalSignQuery:
    @strawberry.field(extensions=[UserAuthExtension(["GET_PATIENT_VITAL_SIGNS"])])
    async def get_patient_vital_signs(
        self, pagination: PaginationInput
    ) -> Response[PaginationNode[PatientVisitingVitalSignNode]]:
        try:
            if not pagination.filter or pagination.filter.key == "visiting_guid":
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Visiting is not defined",
                    data=None,
                )

            visiting = await PatientVisitingBase.get(pagination.filter.value)
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Invalid Visiting",
                    data=None,
                )
            pagination.filter.key = "visiting_id"
            pagination.filter.value = visiting.id
            data = await PatientVisitingVitalSignBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[PatientVisitingVitalSignNode],
                search_columns={},
                with_creator=True,
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_PATIENT_VITAL_SIGN"])])
    async def get_patient_vital_sign(
        self, guid: str
    ) -> Response[PatientVisitingVitalSignNode]:
        try:
            data = PatientVisitingVitalSignBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_PATIENT_VITAL_SIGN_REPORT"])])
    async def get_patient_vital_sign_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = ""
            campus = await get_redis_data("campuses", info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Vital Sign Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            records, summary, new_old, bmi_summary = (
                await PatientVisitingVitalSignBase.get_vital_signs(
                    inputs, info.context.user.campus
                )
            )
            if records:
                user_ids = {
                    getattr(item, "created_by", None)
                    for item in records
                    if hasattr(item, "created_by") and item.created_by is not None
                }
                users_list = await UserBase.get_users_by_ids(list(user_ids))
                data = to_dict(records)
                users_lookup = {user["id"]: user for user in users_list}
                for item in data:
                    created_by_id = item["created_by"]
                    if created_by_id and created_by_id in users_lookup:
                        created_by_data = users_lookup[created_by_id]
                        item["creator"] = (
                            f"{created_by_data['first_name']} {created_by_data['last_name']}"
                        )
                    else:
                        item["creator"] = ""
                env = get_jinja()
                template = env.get_template("reports/vital-sign.html")
                rendered_html = template.render(
                    data=data,
                    title=title,
                    summary=summary,
                    new_old=new_old,
                    bmi_summary=bmi_summary,
                )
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
        extensions=[UserAuthExtension(["GET_PATIENT_HYPERTENSION_VITAL_SIGN_REPORT"])]
    )
    async def get_hypertension_vital_signs_report(
        self, inputs: ReportInput, info: Info
    ) -> Response[ExportFile]:
        try:
            title = ""
            campus = await get_redis_data("campuses", info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Hypertension Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            records, new_old = (
                await PatientVisitingVitalSignBase.get_hypertension_vital_signs(
                    inputs, info.context.user.campus
                )
            )
            if records:
                user_ids = {
                    getattr(item, "created_by", None)
                    for item in records
                    if hasattr(item, "created_by") and item.created_by is not None
                }
                users_list = await UserBase.get_users_by_ids(list(user_ids))
                data = to_dict(records)
                users_lookup = {user["id"]: user for user in users_list}
                for item in data:
                    created_by_id = item["created_by"]
                    if created_by_id and created_by_id in users_lookup:
                        created_by_data = users_lookup[created_by_id]
                        item["creator"] = (
                            f"{created_by_data['first_name']} {created_by_data['last_name']}"
                        )
                    else:
                        item["creator"] = ""
                env = get_jinja()
                template = env.get_template("reports/hypertension-vital-sign.html")
                rendered_html = template.render(
                    data=data,
                    title=title,
                    new_old=new_old,
                )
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


@strawberry.type
class PatientVisitingVitalSignMutation:
    @strawberry.field(extensions=[UserAuthExtension(["REGISTER_PATIENT_VITAL_SIGN"])])
    async def register_patient_vital_sign(
        self, inputs: PatientVisitingVitalSignInput, info: Info
    ) -> Response[PatientVisitingVitalSignNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            visiting = await PatientVisitingBase.get(c_input["visiting_guid"])
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Visiting does not exist",
                    data=None,
                )

            c_input["visiting_id"] = visiting.id
            del c_input["visiting_guid"]
            c_input["body_mass_index"] = calculate_bmi(inputs.weight, inputs.height)
            values = PatientVisitingVitalSignIn(**c_input)

            register = await PatientVisitingVitalSignBase.save_records([values], info)
            if register:
                file_mov = await PatientFileMovementBase.is_exist(
                    {
                        "visiting_id": visiting.id,
                        "file_to": "opd-nurse",
                        "is_received": False,
                    }
                )
                if visiting.service.file_to not in ["clinic"] or (
                    file_mov and file_mov.file_from == "Exemption Approval"
                ):
                    # file_mov = await PatientFileMovementBase.is_exist({'visiting_id': visiting.id,
                    #                                                    'file_to': 'opd-nurse', 'is_received': False})
                    if not file_mov:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"It seems that the file do not belong to you",
                            data=None,
                        )
                    update = FileMovementUpdateStatusIn(
                        **{"guid": file_mov.guid, "is_received": True}
                    )
                    await PatientFileMovementBase.save_records([update], info)
                if not visiting.discharge_status:
                    if visiting.service.file_to not in ["clinic"] or (
                        file_mov and file_mov.file_from == "Exemption Approval"
                    ):
                        # Check clinical note
                        if not await PatientVisitingClinicalNoteBase.is_exist(
                            {"visiting_id": visiting.id}
                        ):
                            file_mov_data = PatientFileMovementIn(
                                **{
                                    "campus_reference": info.context.user.campus,
                                    "file_from": "OPD Nurse",
                                    "file_to": visiting.service.file_to,
                                    "card_number": visiting.patient.card_number,
                                    "reference": register.guid,
                                    "visiting_id": visiting.id,
                                }
                            )
                            await PatientFileMovementBase.save_records(
                                [file_mov_data], info
                            )
                            await WorkingPerformanceBase.register_working_performance(
                                visiting.id, info
                            )

        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message=f"Patient file {visiting.patient.card_number}"
            f" is sent to {visiting.service.file_to.upper()}",
            data=None,
        )
