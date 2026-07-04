import base64
from typing import List

import pdfkit
import strawberry

from src.helpers.others import to_dict, get_jinja, format_date
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import ReportInput, PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zone_stocks.type import DispensingZoneStockSummaryNode
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_orders.types import InventoryRecordNode
from src.modules.inventory_records.services import InventoryRecordBase
from src.setup.redis import get_redis_data
from src.setup.security import UserAuthExtension, Info


@strawberry.type
class InventoryRecordQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_RECORDS'])])
    async def get_inventory_records(self, pagination: PaginationInput, info: Info) -> \
            Response[PaginationNode[InventoryRecordNode]]:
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
                    pagination.filter.key = 'dispensing_id'
                    pagination.filter.value = zone.id
                else:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Please pass Dispensing Zone",
                        data=None
                    )
            else:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Please pass Dispensing Zone",
                    data=None
                )
            where_content = {}
            where_content['type'] = 'D'
            data = await InventoryRecordBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InventoryRecordNode],
                search_columns={'reference', 'type'},
                relationships_to_join=[],
                where_content=where_content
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_RECORD_SUMMARY'])])
    async def get_inventory_record_summary(self, inputs: ReportInput) -> Response[List[DispensingZoneStockSummaryNode]]:
        try:
            if inputs.campus:
                if inputs.filter and inputs.filter.key == 'dispensing_zone':
                    zone = await DispensingZoneBase.is_exist(
                        {'name': inputs.filter.value, 'campus_guid': inputs.campus})
                    if not zone:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Un located dispensing zone",
                            data=None
                        )
                    inputs.filter.value = zone.id
            summary = await InventoryRecordBase.inventory_record_summary(inputs)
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_RECORD_SUMMARY'])])
    async def print_inventory_record_summary(self, inputs: ReportInput) -> Response[ExportFile]:
        try:
            title = ""
            if inputs.campus:
                campus = await get_redis_data('campuses', inputs.campus)
                if campus:
                    title = f"{campus['name']} "
                if inputs.filter and inputs.filter.key == 'dispensing_zone' and inputs.filter.value:
                    zone = await DispensingZoneBase.is_exist(
                        {'name': inputs.filter.value, 'campus_guid': inputs.campus})
                    if not zone:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Un located dispensing zone",
                            data=None
                        )
                    title = f"{title} {zone.name} "
                    inputs.filter.value = zone.id
            else:
                title = "Main Store"
            title = f"{title} Stock Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            summary = await InventoryRecordBase.inventory_record_summary(inputs)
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_RECORD_SUMMARY'])])
    async def print_current_stock(self, inputs: ReportInput) -> Response[ExportFile]:
        try:
            title = ""
            if inputs.campus:
                campus = await get_redis_data('campuses', inputs.campus)
                if campus:
                    title = f"{campus['name']} Campus "
                if inputs.filter and inputs.filter.key == 'dispensing_zone' and inputs.filter.value:
                    zone = await DispensingZoneBase.is_exist(
                        {'name': inputs.filter.value, 'campus_guid': inputs.campus})
                    if not zone:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Un located dispensing zone",
                            data=None
                        )
                    title = f"{title} {zone.name} "
                    inputs.filter.value = zone.id
            else:
                title = "Main "
            title = f"{title} Store Current Stock"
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY_RECORD_SUMMARY'])])
    async def print_inventory_record_summary_schedule(self, inputs: ReportInput) -> Response[ExportFile]:
        try:
            title = ""
            if inputs.campus:
                campus = await get_redis_data('campuses', inputs.campus)
                if campus:
                    title = f"{campus['name']} "
                if inputs.filter and inputs.filter.key == 'dispensing_zone' and inputs.filter.value:
                    zone = await DispensingZoneBase.is_exist(
                        {'name': inputs.filter.value, 'campus_guid': inputs.campus})
                    if not zone:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message="Un located dispensing zone",
                            data=None
                        )
                    title = f"{title} {zone.name} "
                    inputs.filter.value = zone.id
            else:
                title = "Main Store"
            if inputs.guid is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="guid is not defined",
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
            title = f"{title} - {inventory.name} Stock Report from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            inputs.guid = inventory.id
            summary = await InventoryRecordBase.inventory_record_summary_schedule(inputs)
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

@strawberry.type
class InventoryRecordMutation:
    @strawberry.mutation(extensions=[UserAuthExtension(['RESTORE_INVENTORY_RECORD'])])
    async def restore_inventory_record(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await InventoryRecordBase.get(guid)
            if data:
                exist = {
                    'reference': data.reference,
                    'type': data.type,
                    'quantity': data.quantity,
                    'dispensing_id': data.dispensing_id,
                }
                check = await InventoryRecordBase.is_exist(exist, False)
                if len(check) < 2:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="There must have at least 2 record with same reference to complete the restore process.",
                        data=None
                    )
                zone = await DispensingZoneBase.by_id(data.dispensing_id)
                exist = await InventoryRecordBase.is_exist({'reference': f"R/{data.reference}", 'type': 'A', 'inventory_id': data.inventory_id})
                if exist:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Record with same reference already exist.",
                        data=None
                    )
                dispensing_data = {
                    'reference': f"R/{data.reference}",
                    'user': info.context.user.id,
                    'description': f'Duplicate Restoration Record of {data.created_at.strftime("%B %d, %Y")}',
                    'type': 'A',
                    'dispensing_zone_guid': zone.guid,
                    'data': [
                        {
                            'inventory_id': data.inventory_id,
                            'quantity': data.quantity,
                            'is_submitted': False,
                        }
                    ]
                }
                await DispensingZoneStockBase.receive_rabbitmq_restore_inventory_dispensing(dispensing_data)
                return Response(
                    status=True,
                    code=ResponseCode.SUCCESS,
                    message="Inventory Record Restored Successfully",
                    data=None)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None)