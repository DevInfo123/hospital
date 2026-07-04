import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.modules.diseases.services import DiseaseBase
from src.modules.lab_test_deseases.inputs import LabTestDiseaseInput, LabTestDiseaseIn
from src.modules.lab_test_deseases.services import LabTestDiseaseBase
from src.modules.lab_test_deseases.types import LabTestDiseaseNode
from src.modules.lab_tests.services import LabTestBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class LabTestDiseaseQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TEST_DISEASES'])])
    async def get_lab_test_diseases(self, pagination: PaginationInput) -> (Response)[PaginationNode[LabTestDiseaseNode]]:
        try:
            if pagination.filter and pagination.filter.key and pagination.filter.key == 'lab_test_guid':
                lab_test = await LabTestBase.get(pagination.filter.value)
                if not lab_test:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Unknown Lab Test",
                        data=None
                    )
            else:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="lab test not passed",
                    data=None
                )
            pagination.filter.key = 'lab_test_id'
            pagination.filter.value = lab_test.id
            result = LabTestDiseaseBase.get_multi_paginated(pagination=pagination,
                                                            search_columns=['disease.name'],
                                                            search_node=PaginationNode[LabTestDiseaseNode],
                                                            relationships_to_join=['disease'])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TEST_DISEASE'])])
    async def get_lab_test_disease(self, guid: str) -> Response[LabTestDiseaseNode]:
        try:
            data = await LabTestDiseaseBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class LabTestDiseaseMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_LAB_TEST_DISEASE'])])
    async def register_lab_test_disease(self, inputs: LabTestDiseaseInput, info: Info) -> Response[LabTestDiseaseNode]:
        try:
            c_input = inputs.__dict__
            lab_test = await LabTestBase.get(c_input['lab_test_guid'])
            if not lab_test:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Lab test does not exist",
                    data=None)

            c_input['lab_test_id'] = lab_test.id
            del c_input['lab_test_guid']

            if len(inputs.items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one disease",
                                data=None)
            items = inputs.items
            del c_input['items']

            values = []
            for guid in items:
                disease = await DiseaseBase.get(guid)
                if not disease:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Disease does not exist",
                        data=None)
                check_data = {
                    'disease_id': disease.id,
                    'lab_test_id': c_input['lab_test_id'],
                }
                is_exist = await LabTestDiseaseBase.is_exist(check_data)
                if is_exist:
                    if is_exist.guid != c_input['guid']:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"{disease.name} already Exist",
                            data=None)

                values.append(LabTestDiseaseIn(**check_data))
            data = await LabTestDiseaseBase.save_records(values, info)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Lab Test Disease Saved Successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_LAB_TEST_DISEASE'])])
    async def delete_lab_test_disease(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await LabTestDiseaseBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await LabTestDiseaseBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None)
