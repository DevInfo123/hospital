import base64
from typing import List

import pdfkit
import strawberry

from src.helpers.others import to_dict, get_jinja, format_date
from src.helpers.response import Response, ExportFile, ResponseCode
from src.helpers.strawberry_input import ReportInput, PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.diseases.services import DiseaseBase
from src.modules.patent_visiting_lab_tests.inputs import ConfirmVisitingDiseaseInput
from src.modules.patient_visiting_diseases.inputs import VisitingDiseaseSummaryNode, PatientVisitingDiseaseIn
from src.modules.patient_visiting_diseases.services import PatientVisitingDiseaseBase
from src.modules.patient_visiting_diseases.types import PatientVisitingDiseaseNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import get_redis_data
from src.setup.security import UserAuthExtension, Info


@strawberry.type
class PatientVisitingDiseaseQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATENT_VISITING_DISEASE'])])
    async def get_patient_visiting_diseases(self, pagination: PaginationInput) -> (
            Response)[PaginationNode[PatientVisitingDiseaseNode]]:
        try:
            if pagination.filter and pagination.filter.key and pagination.filter.key == 'visiting':
                visiting = await PatientVisitingBase.get(pagination.filter.value)
                if not visiting:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Unknown Visiting",
                        data=None
                    )
            else:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting not passed",
                    data=None
                )
            pagination.filter.key = 'visiting_id'
            pagination.filter.value = visiting.id
            result = PatientVisitingDiseaseBase.get_multi_paginated(pagination=pagination,
                                                                search_columns=['disease.name'],
                                                                search_node=PaginationNode[PatientVisitingDiseaseNode],
                                                                relationships_to_join=['disease'])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)


    @strawberry.field(extensions=[UserAuthExtension(['GET_PATENT_VISITING_DISEASE_SUMMARY'])])
    async def get_patient_visiting_disease_summary(self, inputs: ReportInput) -> Response[
        List[VisitingDiseaseSummaryNode]]:
        try:
            summary = await PatientVisitingDiseaseBase.get_patient_visiting_disease_summary(inputs)
            if summary:
                final_results = []
                for disease in summary:
                    final_results.append(
                        VisitingDiseaseSummaryNode(
                            disease=disease['disease'],
                            staff=disease['staff'],
                            student=disease['student'],
                            others=disease['others'],
                            total=disease['total'],
                            staff_percentage=disease['staff_percentage'],
                            student_percentage=disease['student_percentage'],
                            others_percentage=disease['others_percentage'],
                        ))

                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Summary Generated Successful",
                    data=final_results)
        except Exception as e:
            print(e)
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No record Found",
            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['GET_PATENT_VISITING_DISEASE_SUMMARY'])])
    async def print_patient_visiting_disease_summary(self, inputs: ReportInput) -> Response[ExportFile]:
        try:
            title = ""
            if inputs .campus is not None:
                campus = await get_redis_data('campuses', inputs.campus)
                if campus:
                    title = f"{campus['name']} ({campus['code']}) "
                else:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Campus not found",
                        data=None)

            title = f"{title} General Patient Diseases Report starting from {format_date(inputs.start_date)} TO {format_date(inputs.end_date)}"
            summary = await PatientVisitingDiseaseBase.get_patient_visiting_disease_summary(inputs)
            if summary:
                grand_total = sum(item['total'] for item in summary)
                data = to_dict(summary)
                env = get_jinja()
                template = env.get_template("reports/visiting-disease-summary.html")
                rendered_html = template.render(data=data, title=title, grand_total=grand_total)
                # Use pdfkit to generate the PDF, writing to the BytesIO buffer
                pdf_data = pdfkit.from_string(rendered_html, False, options={'no-outline': None})
                # Convert the PDF byte data to Base64 string
                base64_pdf = base64.b64encode(pdf_data).decode()
                file_name = f"Patient Visiting Report.pdf"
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
class PatientVisitingDiseaseMutation:
    @strawberry.field(extensions=[UserAuthExtension(['CONFIRM_VISITING_DISEASE'])])
    async def confirm_visiting_disease(self, inputs: ConfirmVisitingDiseaseInput, info: Info) -> Response[None]:
        try:
            visiting = await PatientVisitingBase.get(inputs.visiting_guid)
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting not found",
                    data=None)

            if len(inputs.disease_guids) == 0:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Please state what kind of diseases obtained to the patient",
                    data=None)

            lab_test_diseases = []
            for disease in inputs.disease_guids:
                # check disease
                dis = await DiseaseBase.get(disease)
                if not dis:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Some of Disease is not defined",
                        data=None)
                lab_test_diseases.append(PatientVisitingDiseaseIn(**{
                    'visiting_id': visiting.id,
                    'disease_id': dis.id,
                }))

            if lab_test_diseases:
                new_disease_request = [uuid for uuid in inputs.disease_guids]
                current_diseases = await PatientVisitingDiseaseBase.get_patient_visiting_disease_guids(visiting.id)
                missing_disease = list(set(current_diseases) - set(new_disease_request))
                if missing_disease:
                    for d in missing_disease:
                        disease = await DiseaseBase.get(d)
                        if disease:
                            test_disease = await PatientVisitingDiseaseBase.is_exist(
                                {"disease_id": disease.id, "visiting_id": visiting.id})
                            if test_disease:
                                await PatientVisitingDiseaseBase.delete(test_disease, info)
                for ltd in lab_test_diseases:
                    check = await PatientVisitingDiseaseBase.is_exist({
                        'visiting_id': ltd.visiting_id,
                        'disease_id': ltd.disease_id})
                    if not check:
                        await PatientVisitingDiseaseBase.save_records([ltd], info)
                await WorkingPerformanceBase.register_working_performance(visiting.id, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Visiting Disease Saved successful",
                        data=None)
