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
from src.modules.patient_visiting_provisional_diagnosis.inputs import PatientVisitingProvisionalDiagnosisIn
from src.modules.patient_visiting_provisional_diagnosis.services import PatientVisitingProvisionalDiagnosisBase
from src.modules.patient_visiting_provisional_diagnosis.types import PatientVisitingProvisionalDiagnosisNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import get_redis_data
from src.setup.security import UserAuthExtension, Info


@strawberry.type
class PatientVisitingProvisionalDiagnosisQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATENT_VISITING_PROVISIONAL_DIAGNOSIS'])])
    async def get_patient_visiting_provisional_diagnosis(self, pagination: PaginationInput) -> (
            Response)[PaginationNode[PatientVisitingProvisionalDiagnosisNode]]:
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
            result = PatientVisitingProvisionalDiagnosisBase.get_multi_paginated(pagination=pagination,
                                                                search_columns=['disease.name'],
                                                                search_node=PaginationNode[PatientVisitingProvisionalDiagnosisNode],
                                                                relationships_to_join=['disease'])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)


@strawberry.type
class PatientVisitingProvisionalDiagnosisMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PATIENT_VISITING_PROVISIONAL_DIAGNOSIS'])])
    async def register_patient_visiting_provisional_diagnosis(self, inputs: ConfirmVisitingDiseaseInput, info: Info) -> Response[None]:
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
                lab_test_diseases.append(PatientVisitingProvisionalDiagnosisIn(**{
                    'visiting_id': visiting.id,
                    'disease_id': dis.id,
                }))

            if lab_test_diseases:
                new_disease_request = [uuid for uuid in inputs.disease_guids]
                current_diseases = await PatientVisitingProvisionalDiagnosisBase.get_patient_visiting_provisional_diagnosis_guids(visiting.id)
                missing_disease = list(set(current_diseases) - set(new_disease_request))
                if missing_disease:
                    for d in missing_disease:
                        disease = await DiseaseBase.get(d)
                        if disease:
                            test_disease = await PatientVisitingProvisionalDiagnosisBase.is_exist(
                                {"disease_id": disease.id, "visiting_id": visiting.id})
                            if test_disease:
                                await PatientVisitingProvisionalDiagnosisBase.delete(test_disease, info)
                for ltd in lab_test_diseases:
                    check = await PatientVisitingProvisionalDiagnosisBase.is_exist({
                        'visiting_id': ltd.visiting_id,
                        'disease_id': ltd.disease_id})
                    if not check:
                        await PatientVisitingProvisionalDiagnosisBase.save_records([ltd], info)
                await WorkingPerformanceBase.register_working_performance(visiting.id, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Visiting Provisional Diagnosis Saved successful",
                        data=None)
