from typing import List

import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.child_growth_rates.services import ChildGrowthRateBase
from src.modules.child_growths.input import ChildGrowthInput, ChildGrowthIn
from src.modules.child_growths.services import ChildGrowthBase
from src.modules.child_growths.type import ChildGrowthNode
from src.modules.patients.services import PatientBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class ChildGrowthQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_CHILD_GROWTHS'])])
    async def get_child_growths(self, patient_guid: str) -> Response[List[ChildGrowthNode]]:
        try:
            patient = await PatientBase.get(patient_guid)
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Patient",
                    data=None
                )
            data = await ChildGrowthBase.is_exist(query={'patient_id': patient.id}, return_one=False, with_creator=True)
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
class ChildGrowthMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_CHILD_GROWTH'])])
    async def register_child_growth(self, inputs: ChildGrowthInput, info: Info) -> Response[ChildGrowthNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            rate = await ChildGrowthRateBase.get(c_input['rate_guid'])
            if not rate:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Rate does not exist",
                    data=None)

            c_input['rate_id'] = rate.id
            del c_input['rate_guid']

            patient = await PatientBase.get(c_input['patient_guid'])
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient does not exist",
                    data=None)

            c_input['patient_id'] = patient.id
            del c_input['patient_guid']
            values = ChildGrowthIn(**c_input)
            register = await ChildGrowthBase.save_records([values], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Child Growth Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_CHILD_GROWTH'])])
    async def delete_child_growth(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await ChildGrowthBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await ChildGrowthBase.delete(data, info)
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
