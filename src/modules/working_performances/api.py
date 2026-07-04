import base64

import pdfkit
import strawberry

from src.helpers.others import calculate_bmi, format_date, to_dict, get_jinja
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import ReportInput
from src.modules.working_performances.services import WorkingPerformanceBase
from src.modules.working_performances.types import MyWorkingPerformanceNode
from src.setup.redis import get_redis_data
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class WorkingPerformanceQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_WORKING_PERFORMANCE_REPORT'])])
    async def get_working_performance_report(self, inputs: ReportInput, info: Info) -> Response[ExportFile]:
        try:
            title = ""
            campus = await get_redis_data('campuses', inputs.campus)
            if campus:
                title = f"{campus['name']} "
            title = f"{title} Staff Working Performance from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            report = await WorkingPerformanceBase.get_working_performances(inputs, inputs.campus)
            if report:
                data = to_dict(report)
                env = get_jinja()
                template = env.get_template("reports/working-performance.html")
                rendered_html = template.render(data=data, title=title)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Working Performance Report.pdf"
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

    @strawberry.field(extensions=[UserAuthExtension(['MY_WORKING_PERFORMANCE_REPORT'])])
    async def my_working_performance_report(self, inputs: ReportInput, info: Info) -> Response[MyWorkingPerformanceNode]:
        try:
            report = await WorkingPerformanceBase.get_my_working_performances(inputs, info)
            return Response(
                status=True,
                code=ResponseCode.SUCCESS,
                message="Retrieved Successfully",
                data=report
            )
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None)