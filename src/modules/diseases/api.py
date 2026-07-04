import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.diseases.input import DiseaseInput, DiseaseIn
from src.modules.diseases.services import DiseaseBase
from src.modules.diseases.type import DiseaseNode
from src.modules.diseases_categories.services import DiseaseCategoryBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class DiseaseQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_DISEASES'])])
    async def get_diseases(self, pagination: PaginationInput) -> Response[PaginationNode[DiseaseNode]]:
        try:
            data = await DiseaseBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[DiseaseNode],
                search_columns={'name', 'short_name'}
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_DISEASES'])])
    async def get_disease(self, guid: str) -> Response[DiseaseNode]:
        try:
            data = DiseaseBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )


@strawberry.type
class DiseaseMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_DISEASE'])])
    async def register_disease(self, inputs: DiseaseInput, info: Info) -> Response[DiseaseNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            c_input['name'] = inputs.name.upper()
            category = await DiseaseCategoryBase.get(c_input['category_guid'])
            if not category:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Measure unit does not exist",
                    data=None)

            c_input['category_id'] = category.id
            del c_input['category_guid']
            values = DiseaseIn(**c_input)
            register = await DiseaseBase.save_records([values], info, {'name'})
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Disease Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_DISEASE'])])
    async def delete_disease(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await DiseaseBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await DiseaseBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Disease Deleted Successfully",
            data=None)
