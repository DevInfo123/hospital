import base64
import pdfkit
import strawberry

from src.helpers.others import file_headers, get_jinja, to_dict, format_currency
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.invoices.services import InvoiceBase
from src.modules.invoices.type import InvoiceNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InvoiceQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVOICES'])])
    async def get_invoices(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[InvoiceNode]]:
        try:
            if pagination.filter is not None:
                if pagination.filter.key in ['created_by']:
                    pagination.filter.value = info.context.user.id
            where_content = {
                'visiting.campus': info.context.user.campus
            }
            data = await InvoiceBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InvoiceNode],
                search_columns={'number'},
                relationships_to_join=["visiting"],
                where_content=where_content,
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVOICES'])])
    async def get_invoice(self, guid: str) -> Response[InvoiceNode]:
        try:
            data = InvoiceBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_INVOICE'])])
    async def get_patient_visiting_invoice_for_payment(self, reference: str) -> Response[InvoiceNode]:
        try:
            data = await InvoiceBase.get(reference)
            if not data:
                data = None
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.SUCCESS,
                message="Failed to get patient invoices",
                data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['PRINT_INVOICE'])])
    async def print_invoice(self, guid: str) -> Response[ExportFile]:
        try:
            data = await InvoiceBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Invoice not found",
                    data=None
                )
            invoice = to_dict(data)
            env = get_jinja()
            env.filters['format_currency'] = format_currency
            template = env.get_template("invoice.html")
            rendered_html = template.render(data=invoice)
            # Use pdfkit to generate the PDF, writing to the BytesIO buffer
            pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
            # Convert the PDF byte data to Base64 string
            base64_pdf = base64.b64encode(pdf_data).decode()
            # print(base64_pdf)
            file_name = f"invoice {data.number}.pdf"
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=ExportFile(base64_data=base64_pdf, file_name=file_name)
            )
        except Exception as e:
            print(e)
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=None
            )
