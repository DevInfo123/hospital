import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, CollegeInput, CollegeInsertInput
from src.helpers.strawberry_types import PaginationNode, CollegeNode
from src.modules.campuses.services import CampusBase
from src.modules.colleges.services import CollegeBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class CollegeQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_colleges(self, pagination: PaginationInput) -> Response[PaginationNode[CollegeNode]]:
        try:
            data = await CollegeBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[CollegeNode],
                search_columns={'name', 'code', 'campus.name', 'campus.code'},
                relationships_to_join=["campus"],
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Colleges Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_college(self, guid: str) -> Response[CollegeNode]:
        try:
            data = CollegeBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="College Retrieved Successfully",
            data=data
        )


@strawberry.type
class CollegeMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_COLLEGE'])])
    async def register_college(self, inputs: CollegeInput, info: Info) -> Response[CollegeNode]:
        try:
            c_input = inputs.__dict__
            campus = await CampusBase.get(c_input['campus_guid'])
            if not campus:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Campus does not exist",
                    data=None)

            c_input['campus_id'] = campus.id
            del c_input['campus_guid']
            check = await CollegeBase.is_exist(c_input)
            if check:
                if check.guid != inputs.guid:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message=f"College with name {inputs.name} already exit in {campus.name}", data=None)

            values = CollegeInsertInput(**c_input)
            register = await CollegeBase.save_records([values], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="College saved successful", data=register)
