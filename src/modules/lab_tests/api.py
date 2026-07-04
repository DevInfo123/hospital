import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.helpers.strawberry_types import CreatedBy
from src.modules.lab_test_groups.services import LabTestGroupBase
from src.modules.lab_tests.inputs import LabTestInput, LabTestIn
from src.modules.lab_tests.services import LabTestBase
from src.modules.lab_tests.types import LabTestNode
from src.setup.security import Info, UserAuthExtension
from typing import Optional


@strawberry.type
class LabTestQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TESTS'])])
    async def get_lab_tests(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[LabTestNode]]:
        try:
            where_content = {}
            campus_guid = None
            if pagination.filter and pagination.filter.key:
                group = await LabTestGroupBase.get(pagination.filter.value)
                if not group:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Unknown Group",
                        data=None
                    )
                pagination.filter.key = 'group_id'
                pagination.filter.value = group.id


            # 2. Safely handle pagination.content
            if pagination.content and pagination.content.key:
                # Check if this is the lab_page toggle
                if pagination.content.key == 'lab_page':
                    allowed_campuses = ['71bd79e0-d832-4c47-ae29-8c53f38ae6d2',
                                        '0b414402-d929-4c14-9bb6-07f148aac96a']
                    user_campus = getattr(info.context.user, 'campus', None)
                    if user_campus in allowed_campuses:
                        campus_guid = user_campus
                else:
                    # If it's not lab_page, treat it as a standard filter
                    where_content[pagination.content.key] = True

            result = await LabTestBase.get_multi_paginated_labtest(pagination=pagination,
                                                     search_columns=['name'],
                                                     search_node=PaginationNode[LabTestNode],
                                                     where_content=where_content,
                                                     fields_to_load=[],
                                                        campus_guid= campus_guid,
                                                           )
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TEST'])])
    async def get_lab_test(self, guid: str) -> Response[LabTestNode]:
        try:
            data = await LabTestBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class LabTestMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_LAB_TEST'])])
    async def register_lab_test(self, inputs: LabTestInput, info: Info) -> Response[LabTestNode]:
        try:
            c_input = inputs.__dict__

            # 1. Get the campus from the logged-in user context
            user = info.context.user
            if not user or not hasattr(user, 'campus'):
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unauthorized: User campus not found",
                    data=None)

            # 2. Inject campus into the input dictionary
            c_input['campus_guid'] = user.campus

            # check campus
            group = await LabTestGroupBase.get(c_input['group_guid'])
            if not group:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Group does not exist",
                    data=None)

            c_input['group_id'] = group.id
            del c_input['group_guid']

            check_data = {
                'group_id': c_input['group_id'],
                'name': c_input['name'],
                'campus_guid': c_input['campus_guid'],
                # 'require_high_blood': c_input['require_high_blood'],
                # 'is_blood_test': c_input['is_blood_test'],
            }
            is_exist = await LabTestBase.is_exist(check_data)
            if is_exist:
                if is_exist.guid != c_input['guid']:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Entry  already Exist",
                        data=None)

            values = LabTestIn(**c_input)
            data = await LabTestBase.save_records([values], info)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Lab Test Saved Successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_LAB_TEST'])])
    async def delete_lab_test(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await LabTestBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await LabTestBase.delete(data, info)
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
