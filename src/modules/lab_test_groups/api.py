import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.lab_test_groups.input import LabTestGroupInput
from src.modules.lab_test_groups.services import LabTestGroupBase
from src.modules.lab_test_groups.type import LabTestGroupNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class LabTestGroupQuery:
    @strawberry.field(extensions=[UserAuthExtension(["GET_LAB_TEST_GROUPS"])])
    async def get_lab_test_groups(
        self, pagination: PaginationInput
    ) -> Response[PaginationNode[LabTestGroupNode]]:
        try:
            # This is added to filter an individual group eg, ophthalmology
            where_content = {}

            if pagination.filter and pagination.filter.key == "fileTo":
                where_content["file_to"] = pagination.filter.value

            data = await LabTestGroupBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[LabTestGroupNode],
                search_columns={"name"},
                where_content=where_content if where_content else None,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_LAB_TEST_GROUP"])])
    async def get_lab_test_group(self, guid: str) -> Response[LabTestGroupNode]:
        try:
            data = LabTestGroupBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data,
        )


@strawberry.type
class LabTestGroupMutation:
    @strawberry.field(extensions=[UserAuthExtension(["REGISTER_LAB_TEST_GROUP"])])
    async def register_lab_test_group(
        self, inputs: LabTestGroupInput, info: Info
    ) -> Response[LabTestGroupNode]:
        try:
            register = await LabTestGroupBase.save_records([inputs], info, {"name"})
        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Laboratory Test Group Saved successful",
            data=register,
        )
