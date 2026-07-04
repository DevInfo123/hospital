import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.colleges.inputs import DepartmentInput, DepartmentIn
from src.modules.colleges.services import CollegeBase
from src.modules.colleges.types import DepartmentNode
from src.modules.departments.services import DepartmentBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class DepartmentQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_departments(self, pagination: PaginationInput) -> Response[PaginationNode[DepartmentNode]]:
        try:
            data = await DepartmentBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[DepartmentNode],
                search_columns={'name', 'code'}
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Department Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_department(self, guid: str) -> Response[DepartmentNode]:
        try:
            data = DepartmentBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Department Retrieved Successfully",
            data=data
        )


@strawberry.type
class DepartmentMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_DEPARTMENT'])])
    async def register_department(self, inputs: DepartmentInput, info: Info) -> Response[DepartmentNode]:
        try:
            c_input = inputs.__dict__
            college = await CollegeBase.get(c_input['college_guid'])
            if not college:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="College does not exist",
                    data=None)

            c_input['college_id'] = college.id
            del c_input['college_guid']
            check = await DepartmentBase.is_exist(c_input)
            if check:
                if check.guid != inputs.guid:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"Department with name {inputs.name} already exit in {college.name}", data=None)

            values = DepartmentIn(**c_input)
            register = await DepartmentBase.save_records([values], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Department saved successful", data=register)
