import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.modules.area_of_residences.services import AreaOfResidenceBase
from src.modules.patients.input import PatientInput, PatientIn
from src.modules.patients.services import PatientBase
from src.modules.patients.type import PatientNode
from src.setup.redis import generate_card_number
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PatientQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENTS'])])
    async def get_patients(self, pagination: PaginationInput) -> Response[PaginationNode[PatientNode]]:
        try:
            search_columns = ['full_name', 'first_name', 'last_name', 'card_number', 'phone_number']  # define search column here
            data = await PatientBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[PatientNode],  # Ensure PaginatedUser is correctly defined for the response
                relationships_to_join=[],  # Add any necessary relationships to join
                fields_to_load=[],  # Specify the fields to load
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=False,
            message="Patient Saved Successfully!",
            code=ResponseCode.SUCCESS,
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT'])])
    async def get_patient(self, guid: str) -> Response[PatientNode]:
        try:
            data = await PatientBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=False,
            message="Patient Saved Successfully!",
            code=ResponseCode.SUCCESS,
            data=data
        )


@strawberry.type
class PatientMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PATIENT'])])
    async def register_patient(self, inputs: PatientInput, info: Info) -> Response[PatientNode]:
        try:
            c_input = inputs.__dict__
            residence = await AreaOfResidenceBase.get(c_input['area_of_residence_guid'])
            if not residence:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Residence Area does not exist",
                    data=None)

            c_input['area_of_residence_id'] = residence.id
            del c_input['area_of_residence_guid']
            if inputs.guid:
                patient = await PatientBase.get(inputs.guid)
                c_input['card_number'] = patient.card_number
            else:
                c_input['card_number'] = await generate_card_number()
            c_input['first_name'] = inputs.first_name.lower()
            c_input['last_name'] = inputs.last_name.lower()
            c_input['phone_number'] = inputs.phone_number.replace(' ', '')
            if c_input['middle_name']:
                c_input['middle_name'] = inputs.middle_name.lower()
            c_input['full_name'] = f"{c_input['first_name']} {c_input['middle_name']} {c_input['last_name']}"
            values = PatientIn(**c_input)
            save = await PatientBase.save_records([values], info)
            data = await PatientBase.get(save.guid)
        except Exception as e:
            print(e)
            return Response(
                status=False,
                message="Failed to save patient!",
                code=ResponseCode.BAD_REQUEST,
                data=None
            )
        return Response(
            status=True,
            message="Patient Saved Successfully!",
            code=ResponseCode.SUCCESS,
            data=data
        )
