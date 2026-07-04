import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.patients.services import PatientBase
from src.modules.postinatal.input import PostnatalInput, PostnatalIn
from src.modules.postinatal.services import PostnatalBase
from src.modules.postinatal.type import PostnatalNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PostnatalQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_POSTNATAL'])])
    async def get_postnatal(self, patient_guid: str) -> Response[PostnatalNode]:
        try:
            patient = await PatientBase.get(patient_guid)
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown patient",
                    data=None
                )
            data = await PostnatalBase.is_exist({'patient_id': patient.id})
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
class PostnatalMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_POSTNATAL'])])
    async def register_postnatal(self, inputs: PostnatalInput, info: Info) -> Response[PostnatalNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            patient = await PatientBase.get(c_input['patient_guid'])
            if not patient:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient does not exist",
                    data=None)

            c_input['patient_id'] = patient.id
            del c_input['patient_guid']
            values = PostnatalIn(**c_input)
            await PostnatalBase.save_records([values], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Postnatal Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_POSTNATAL'])])
    async def delete_postnatal(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PostnatalBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await PostnatalBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Postnatal Details Deleted Successfully",
            data=None)
