import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.patient_visiting_services.inputs import PatientVisitingServiceInput
from src.modules.patient_visiting_services.services import PatientVisitingServicesBase
from src.modules.patient_visiting_services.types import PatientVisitingServiceNode
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class PatientVisitingServiceQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_SERVICES'])])
    async def get_patient_visiting_services(self, pagination: PaginationInput) -> Response[PaginationNode[PatientVisitingServiceNode]]:
        try:
            data = await PatientVisitingServicesBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[PatientVisitingServiceNode],
                search_columns={'name'}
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_SERVICES'])])
    async def get_patient_visiting_service(self, guid: str) -> Response[PatientVisitingServiceNode]:
        try:
            data = await PatientVisitingServicesBase.get(guid)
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
class PatientVisitingServiceMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PATIENT_VISITING_SERVICE'])])
    async def register_patient_visiting_service(self, inputs: PatientVisitingServiceInput, info: Info) -> Response[PatientVisitingServiceNode]:
        try:
            register = await PatientVisitingServicesBase.save_records([inputs], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Service Saved successful", data=register)
