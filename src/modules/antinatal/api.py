from typing import List

import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.antinatal.input import AntinatalInput, AntinatalIn
from src.modules.antinatal.services import AntinatalBase
from src.modules.antinatal.type import AntinatalNode
from src.modules.patients.services import PatientBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class AntinatalQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_ANTINATAL'])])
    async def get_antinatal(self, patient_guid: str) -> Response[List[AntinatalNode]]:
        try:
            patient = await PatientBase.get(patient_guid)
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Patient",
                    data=None
                )
            data = await AntinatalBase.is_exist(query={'patient_id': patient.id}, return_one=False, with_creator=True)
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
class AntinatalMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_ANTINATAL'])])
    async def register_antinatal(self, inputs: AntinatalInput, info: Info) -> Response[AntinatalNode]:
        try:
            c_input = inputs.__dict__

            patient = await PatientBase.get(c_input['patient_guid'])
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient does not exist",
                    data=None)

            c_input['patient_id'] = patient.id
            del c_input['patient_guid']
            values = AntinatalIn(**c_input)
            register = await AntinatalBase.save_records([values], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Antinatal Saved successful", data=register)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_ANTINATAL'])])
    async def delete_antinatal(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await AntinatalBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await AntinatalBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Antinatal Deleted Successfully",
            data=None)
