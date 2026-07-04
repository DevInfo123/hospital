import base64
from typing import List

import pdfkit
import strawberry

from src.helpers.others import format_date, to_dict, get_jinja, calculate_age
from src.helpers.response import ResponseData, Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput, PaginationNode, ReportInput
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase, MedicationDispensingZoneBase, \
    LaboratoryDispensingZoneBase
from src.modules.dispensing_zone_stocks.type import DispensingZoneStockInventoryNode, DispensingZoneStockSummaryNode
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_records.services import InventoryRecordBase
from src.setup.redis import get_redis_data
from src.setup.security import Info, UserAuthExtension
from src.modules.users.services import UserBase


@strawberry.type
class DispensingZoneStockQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_DISPENSING_ZONE_STOCKS'])])
    async def get_dispensing_zone_stocks(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[DispensingZoneStockInventoryNode]]:
        try:
            search_columns = ['inventory.name']  # define search column here
            if not pagination.filter or pagination.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )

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

            data = await DispensingZoneStockBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[DispensingZoneStockInventoryNode],
                relationships_to_join=["inventory"],  # Add any necessary relationships to join
                fields_to_load=[],  # Specify the fields to load
            )
        except Exception as e:
            print(e)
            data = []
        return Response(status=True, code=ResponseCode.SUCCESS, message="Success",
                        data=data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_DISPENSING_ZONE_STOCKS'])])
    async def get_dispensing_zone_stock(self, guid: str) -> Response[DispensingZoneStockInventoryNode]:
        try:
            data = await DispensingZoneStockBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(status=True, code=ResponseCode.SUCCESS, message="Success",
                        data=data)

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_STOCK_REPORT'])])
    async def get_dispensing_zone_stock_summary(self, inputs: ReportInput, info: Info) -> Response[List[DispensingZoneStockSummaryNode]]:
        try:
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )
            zone = await DispensingZoneBase.is_exist({'name': inputs.filter.value, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )
            inputs.filter.value = zone.id
            summary = await DispensingZoneStockBase.dispensing_zone_stock_summary(inputs)
            if summary:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Summary Generated Successful",
                    data=summary)
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_STOCK_REPORT'])])
    async def print_dispensing_zone_stock_summary(self, inputs: ReportInput, info: Info) -> Response[ExportFile]:
        try:
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )

            zone = await DispensingZoneBase.is_exist({'name': inputs.filter.value, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )

            title = ""
            campus = await get_redis_data('campuses', info.context.user.campus)
            if campus:
                title = f"{campus['name']} "

            title = f"{title} {zone.name} Stock Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            inputs.filter.value = zone.id
            summary = await DispensingZoneStockBase.dispensing_zone_stock_summary(inputs)
            if summary:

                data = to_dict(summary)
                env = get_jinja()
                template = env.get_template("reports/stock-summary.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report Schedule.pdf"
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

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_STOCK_REPORT'])])
    async def print_current_dispensing_zone_stock(self, inputs: ReportInput, info: Info) -> Response[ExportFile]:
        try:
            title = ""
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )
            zone = await DispensingZoneBase.is_exist({'name': inputs.filter.value, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )
            campus = await get_redis_data('campuses', info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} ({zone.name}) Store Current Stock"
            inputs.filter.value = zone.id
            inputs.campus = info.context.user.campus
            summary = await InventoryRecordBase.get_current_stock(inputs)
            if summary:
                data = to_dict(summary)
                env = get_jinja()
                template = env.get_template("reports/inventory-balance.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report Schedule.pdf"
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

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_STOCK_REPORT'])])
    async def print_dispensing_zone_stock_summary_schedule(self, inputs: ReportInput, info: Info) -> Response[ExportFile]:
        try:
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )

            if inputs.guid is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="guid is not defined",
                    data=None
                )

            zone = await DispensingZoneBase.is_exist(
                {'name': inputs.filter.value, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )

            inventory = await InventoryBase.get(inputs.guid)
            if not inventory:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located inventory zone",
                    data=None
                )
            inputs.guid = inventory.id
            title = ""
            campus = await get_redis_data('campuses', info.context.user.campus)
            if campus:
                title = f"{campus['name']} "

            title = f"{title} {zone.name} - {inventory.name} Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            inputs.filter.value = zone.id
            summary = await DispensingZoneStockBase.dispensing_zone_stock_summary_schedule(inputs)
            if summary:
                data = to_dict(summary)
                env = get_jinja()
                template = env.get_template("reports/stock-summary-schedule.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Collection Report Schedule.pdf"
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

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_MEDICATION_REPORT'])])
    async def print_dispensing_zone_stock_summary_schedule_medications(self, inputs: ReportInput, info: Info) -> Response[
        ExportFile]:
        try:
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )

            zone = await DispensingZoneBase.is_exist(
                {'name': inputs.filter.value, 'campus_guid': info.context.user.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )

            title = ""
            campus = await get_redis_data('campuses', info.context.user.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} {zone.name} - Medication Dispensing Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            inputs.filter.value = zone.id
            summary = await MedicationDispensingZoneBase.dispensing_zone_stock_summary_schedule_medications(inputs, campus['guid'])
            if summary:
                top10 = await MedicationDispensingZoneBase.get_top_10_usage(inputs, campus['guid'])
                data = to_dict(summary)
                # collect both ids once
                created_ids = {item.created_by for item in summary if getattr(item, "created_by", None)}
                updated_ids = {item.updated_by for item in summary if getattr(item, "updated_by", None)}

                all_ids = list(created_ids.union(updated_ids))

                # fetch users once only
                users_list = await UserBase.get_users_by_ids(all_ids)
                users_lookup = {user['id']: user for user in users_list}

                for item in data:
                    c_id = item.get("created_by")
                    u_id = item.get("updated_by")

                    item[
                        "creator"] = f"{users_lookup[c_id]['first_name']} {users_lookup[c_id]['last_name']}" if c_id in users_lookup else ""
                    item[
                        "updator"] = f"{users_lookup[u_id]['first_name']} {users_lookup[u_id]['last_name']}" if u_id in users_lookup else ""

                env = get_jinja()
                template = env.get_template("reports/medication-dispensing-summary-schedule.html")
                rendered_html = template.render(data=data, title=title, top10=top10)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Medication Dispensing.pdf"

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

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_LABORATORY_UNATTENDED_REPORT'])])
    async def print_dispensing_zone_stock_summary_schedule_laboratory_unattended(self, inputs: ReportInput, info: Info) -> \
    Response[
        ExportFile]:
        try:
            if not inputs.filter or inputs.filter.key != 'dispensing_zone':
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="dispensing_zone is not defined",
                    data=None
                )

            zone = await DispensingZoneBase.is_exist(
                {'name': inputs.filter.value, 'campus_guid': inputs.campus})
            if not zone:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Un located dispensing zone",
                    data=None
                )

            title = ""
            campus = await get_redis_data('campuses', inputs.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Campus - {zone.name} Unattended Patient Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            inputs.filter.value = zone.id
            summary = await LaboratoryDispensingZoneBase.dispensing_zone_stock_summary_schedule_laboratory_unattended(inputs)
            if summary:
                data = to_dict(summary)
                # collect both ids once
                created_ids = {item.created_by for item in summary if getattr(item, "created_by", None)}
                updated_ids = {item.updated_by for item in summary if getattr(item, "updated_by", None)}

                all_ids = list(created_ids.union(updated_ids))

                # fetch users once only
                users_list = await UserBase.get_users_by_ids(all_ids)
                users_lookup = {user['id']: user for user in users_list}

                for item in data:
                    c_id = item.get("created_by")
                    u_id = item.get("updated_by")

                    item[
                        "creator"] = f"{users_lookup[c_id]['first_name']} {users_lookup[c_id]['last_name']}" if c_id in users_lookup else ""
                    item[
                        "updator"] = f"{users_lookup[u_id]['first_name']} {users_lookup[u_id]['last_name']}" if u_id in users_lookup else ""

                env = get_jinja()
                template_data = env.get_template("reports/unattended-laboratory-patient-dispensing-summary-schedule.html")
                rendered_html_data = template_data.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html_data, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Laboratory Unattended Patients.pdf"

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

    @strawberry.field(extensions=[UserAuthExtension(['DISPENSING_ZONE_DOSAGE_EXCEED_REPORT'])])
    async def print_dispensing_zone_dosage_exceed_summary_schedule_medications(self, inputs: ReportInput, info: Info) -> \
    Response[
        ExportFile]:
        try:
            title = f"Exceed Patient Dosage Report Schedule from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"

            summary = await MedicationDispensingZoneBase.exceed_patient_dosage(inputs)
            people_raw = await MedicationDispensingZoneBase.dispensing_people_insurance_summary(inputs)

            if summary:
                data = to_dict(summary)
                # collect both ids once
                created_ids = {item.created_by for item in summary if getattr(item, "created_by", None)}
                updated_ids = {item.updated_by for item in summary if getattr(item, "updated_by", None)}

                all_ids = list(created_ids.union(updated_ids))

                # fetch users once only
                users_list = await UserBase.get_users_by_ids(all_ids)
                users_lookup = {user['id']: user for user in users_list}

                # collect user IDs
                user_ids = {row["user_id"] for row in people_raw if row["user_id"]}

                users = await UserBase.get_users_by_ids(list(user_ids))

                users_lookup_simple = {
                    u["id"]: f"{u['first_name']} {u['last_name']}"
                    for u in users
                }

                # dynamic insurance list
                insurance_codes = sorted(
                    {row["insurance"] for row in people_raw}
                )

                # pivot table
                people_summary = {}

                for row in people_raw:
                    user_id = row["user_id"]
                    insurance = row["insurance"]
                    exceeded = row["exceeded"] or 0

                    if user_id not in people_summary:
                        people_summary[user_id] = {
                            "name": users_lookup_simple.get(user_id, "UNKNOWN"),
                            "total": 0
                        }
                        for ins in insurance_codes:
                            people_summary[user_id][ins] = 0

                    people_summary[user_id][insurance] += exceeded
                    people_summary[user_id]["total"] += exceeded

                people_summary = list(people_summary.values())

                # sort by total (highest first)
                people_summary.sort(key=lambda x: x["total"], reverse=True)

                for item in data:
                    dob = item["visiting"]["patient"].get("date_of_birth")
                    item["visiting"]["patient"]["age"] = calculate_age(dob)
                    c_id = item.get("created_by")
                    u_id = item.get("updated_by")

                    item[
                        "creator"] = f"{users_lookup[c_id]['first_name']} {users_lookup[c_id]['last_name']}" if c_id in users_lookup else ""
                    item[
                        "updator"] = f"{users_lookup[u_id]['first_name']} {users_lookup[u_id]['last_name']}" if u_id in users_lookup else ""

                    # # collect user IDs

                env = get_jinja()
                template = env.get_template("reports/exceed-patient-dosage-summary-schedule.html")
                rendered_html = template.render(data=data, title=title, people_summary=people_summary, insurance_codes=insurance_codes)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Exceed Patient Dosage.pdf"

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