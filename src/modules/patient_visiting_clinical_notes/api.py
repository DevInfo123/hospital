import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.patient_visiting_clinical_notes.inputs import ClinicalNoteInput, ClinicalNoteIn
from src.modules.patient_visiting_clinical_notes.services import PatientVisitingClinicalNoteBase
from src.modules.patient_visiting_clinical_notes.types import ClinicalNoteNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class ClinicalNoteQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_VISITING_CLINICAL_NOTE'])])
    async def get_visiting_clinical_note(self, visiting_guid: str) -> Response[ClinicalNoteNode]:
        try:
            # get visiting
            visiting = await PatientVisitingBase.get(visiting_guid)
            if visiting is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Visiting does not exist",
                    data=None)

            data = await PatientVisitingClinicalNoteBase.is_exist({'visiting_id': visiting.id})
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
class ClinicalNoteMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_VISITING_CLINICAL_NOTE'])])
    async def register_visiting_clinical_note(self, inputs: ClinicalNoteInput, info: Info) -> Response[ClinicalNoteNode]:
        try:
            c_data = inputs.__dict__
            # get visiting
            visiting = await PatientVisitingBase.get(c_data['visiting_guid'])
            if visiting is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Visiting does not exist",
                    data=None)

            del c_data['visiting_guid']
            c_data['visiting_id'] = visiting.id

            register = await PatientVisitingClinicalNoteBase.save_records([ClinicalNoteIn(**c_data)], info)
            await WorkingPerformanceBase.register_working_performance(visiting.id, info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Clinical note Saved successful", data=register)
