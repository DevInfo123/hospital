from typing import List

import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.family_planing.input import FamilyPlaningInput, FamilyPlaningIn
from src.modules.family_planing.services import FamilyPlaningBase
from src.modules.family_planing.type import FamilyPlaningNode
from src.modules.family_planing_methodologies.services import FamilyPlaningMethodologyBase
from src.modules.patients.services import PatientBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class FamilyPlaningQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_FAMILY_PLANING'])])
    async def get_family_planing(self, patient_guid: str) -> Response[List[FamilyPlaningNode]]:
        try:
            patient = await PatientBase.get(patient_guid)
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Patient",
                    data=None
                )
            data = await FamilyPlaningBase.is_exist(query={'patient_id': patient.id}, return_one=False, with_creator=True)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )



@strawberry.type
class FamilyPlaningMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_FAMILY_PLANING'])])
    async def register_family_planing(self, inputs: FamilyPlaningInput, info: Info) -> Response[FamilyPlaningNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            methodology = await FamilyPlaningMethodologyBase.get(c_input['methodology_guid'])
            if not methodology:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Methodology does not exist",
                    data=None)

            c_input['methodology_id'] = methodology.id
            del c_input['methodology_guid']

            patient = await PatientBase.get(c_input['patient_guid'])
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient does not exist",
                    data=None)

            c_input['patient_id'] = patient.id
            del c_input['patient_guid']
            values = FamilyPlaningIn(**c_input)
            register = await FamilyPlaningBase.save_records([values], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Family Planing Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_FAMILY_PLANING'])])
    async def delete_family_planing(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await FamilyPlaningBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await FamilyPlaningBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Family Planing Deleted Successfully",
            data=None)
