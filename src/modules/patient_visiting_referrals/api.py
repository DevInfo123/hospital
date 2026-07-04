from typing import List

import strawberry

from src.modules.institutions.services import InstitutionBase
from src.helpers.response import Response, ResponseCode
from src.modules.patient_visiting_referrals.input import PatientVisitingReferralInput, PatientVisitingReferralIn
from src.modules.patient_visiting_referrals.services import PatientVisitingReferralBase
from src.modules.patient_visiting_referrals.type import PatientVisitingReferralNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.referral_types.services import ReferralTypeBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PatientVisitingReferralQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_REFERRAL'])])
    async def get_patient_visiting_referral(self, visiting_guid: str) -> Response[PatientVisitingReferralNode]:

        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Visiting",
                    data=None
                )

            data = await PatientVisitingReferralBase.is_exist({'visiting_id': visiting.id}, return_one=True)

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
class PatientVisitingReferralMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PATIENT_VISITING_REFERRAL'])])
    async def register_patient_visiting_referral(self, inputs: PatientVisitingReferralInput, info: Info) -> Response[PatientVisitingReferralNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            referral_type = await ReferralTypeBase.get(c_input['referral_type_guid'])
            if not referral_type:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Referral Type does not exist",
                    data=None)

            c_input['referral_type_id'] = referral_type.id
            del c_input['referral_type_guid']

            visiting = await PatientVisitingBase.get(c_input['visiting_guid'])
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Patient Visiting does not exist",
                    data=None)

            c_input['visiting_id'] = visiting.id
            del c_input['visiting_guid']

            institution = await InstitutionBase.get(c_input['institution_guid'])
            if not institution:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Institution does not exist",
                    data=None
                )
            c_input['institution_id'] = institution.id
            del c_input['institution_guid']

            values = PatientVisitingReferralIn(**c_input)
            await PatientVisitingReferralBase.save_records([values], info)
            await PatientVisitingBase.update(visiting, {"is_referred": True}, info)

        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Patient Visiting Referral Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_PATIENT_VISITING_REFERRAL'])])
    async def delete_patient_visiting_referral(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await PatientVisitingReferralBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await PatientVisitingReferralBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Patient Visiting Referral Deleted Successfully",
            data=None)
