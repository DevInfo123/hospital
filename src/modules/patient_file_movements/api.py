import base64
import random
from datetime import time
from typing import List

import pdfkit
import strawberry

from src.helpers.others import format_date, to_dict, get_jinja
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput, ReportInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.dispensing_zone_stocks.services import MedicationDispensingZoneBase
from src.modules.patient_file_movements.inputs import PatientFileMovementInput
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_file_movements.types import PatientFileMovementNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.patient_visitings.type import PatientVisitingExemptionNode
from src.setup.redis import get_redis_data
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension
from src.modules.users.services import UserBase


@strawberry.type
class PatientFileMovementQuery:
    @strawberry.field(extensions=[UserAuthExtension(['RECEIVE_PATIENT_FILES'])])
    async def receive_patient_files(self, pagination: PaginationInput, info: Info) ->\
            Response[PaginationNode[PatientFileMovementNode]]:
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
            data = await PatientFileMovementBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[PatientFileMovementNode],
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

    @strawberry.field(extensions=[UserAuthExtension(['RECEIVE_PATIENT_FILES'])])
    async def receive_patient_file(self, guid: str) -> Response[PatientFileMovementNode]:
        try:
            data = PatientFileMovementBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['HOSPITAL_PATIENT_VISITING_DAY_NIGHT_REPORT'])])
    async def print_hospital_patient_visiting_day_night(self, inputs: ReportInput, info: Info) -> \
            Response[
                ExportFile]:
        try:
            title = ""
            campus = await get_redis_data('campuses', inputs.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Campus - Day and Night Patients Visiting Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)} (7:00 PM - 7:30 AM)"
            summary = await PatientFileMovementBase.hospital_day_night_visiting_summary_schedule(inputs)
            if summary:
                data = to_dict(summary)
                # collect both ids once
                created_ids = {item.created_by for item in summary if getattr(item, "created_by", None)}
                updated_ids = {item.updated_by for item in summary if getattr(item, "updated_by", None)}

                all_ids = list(created_ids.union(updated_ids))

                # fetch users once only
                users_list = await UserBase.get_users_by_ids(all_ids)
                users_lookup = {user['id']: user for user in users_list}

                day_count = 0
                night_count = 0
                for item in data:
                    c_id = item.get("created_by")
                    u_id = item.get("updated_by")

                    item[
                        "creator"] = f"{users_lookup[c_id]['first_name']} {users_lookup[c_id]['last_name']}" if c_id in users_lookup else ""
                    item[
                        "updator"] = f"{users_lookup[u_id]['first_name']} {users_lookup[u_id]['last_name']}" if u_id in users_lookup else ""

                    created_at = item.get("created_at")

                    if created_at:
                        visit_time = created_at.time()
                        night_start = time(19, 0)  # 7:00 PM
                        night_end = time(7, 30)  # 7:30 AM

                        # Night period crosses midnight
                        if visit_time >= night_start or visit_time <= night_end:
                            item["visit_period"] = "NIGHT"
                            night_count += 1
                        else:
                            item["visit_period"] = "DAY"
                            day_count += 1
                    else:
                        item["visit_period"] = ""

                env = get_jinja()
                template = env.get_template("reports/hospital-visiting-day-night-summary-schedule.html")

                total_count = day_count + night_count

                # Avoid division by zero
                day_percent = (day_count / total_count * 100) if total_count > 0 else 0
                night_percent = (night_count / total_count * 100) if total_count > 0 else 0
                total_percent = 100  # total is always 100%

                summary = {
                    "day": day_count,
                    "day_percent": round(day_percent, 2),
                    "night": night_count,
                    "night_percent": round(night_percent, 2),
                    "total": total_count,
                    "total_percent": total_percent
                }

                rendered_html = template.render(data=data, title=title, summary=summary)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Day and Night Patients.pdf"

                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Retrieved Successfully",
                    data=ExportFile(base64_data=base64_pdf, file_name=file_name)
                )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None)

@strawberry.type
class PatientFileMovementMutation:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def cancel_patient_movement_file(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PatientFileMovementBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"File Not Found",
                )

            if data.is_received:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"File already processed",
                )
            await PatientFileMovementBase.update(data, {'is_received': True}, info)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Patient File Closed Successfully",
            data=None
        )

