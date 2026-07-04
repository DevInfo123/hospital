import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.models.dispensing_zones import DispensingZoneType
from src.modules.dispensing_zones.inputs import DispensingZoneInput, DispensingZoneIn
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.dispensing_zones.types import DispensingZoneNode
from src.modules.measure_units.services import MeasureUnitBase
from src.setup.redis import get_redis_data
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class DispensingZoneQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_DISPENSING_ZONE'])])
    async def get_dispensing_zones(self, pagination: PaginationInput) -> Response[PaginationNode[DispensingZoneNode]]:
        try:
            data = await DispensingZoneBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[DispensingZoneNode],
                search_columns={'name'},
                relationships_to_join=[],
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_DISPENSING_ZONE'])])
    async def get_dispensing_zone(self, guid: str) -> Response[DispensingZoneNode]:
        try:
            data = DispensingZoneBase.get(guid)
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
class DispensingZoneMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_DISPENSING_ZONE'])])
    async def register_dispensing_zone(self, inputs: DispensingZoneInput, info: Info) -> Response[DispensingZoneNode]:
        try:
            c_input = inputs.__dict__
            allowed_types = [item.value for item in DispensingZoneType]
            if c_input['name'] not in allowed_types:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Invalid item type: {inputs.inventory_type}. Must be one of {allowed_types}.",
                    data=None)
            check = await DispensingZoneBase.is_exist({'name': c_input['name'],
                                                       'campus_guid': c_input['campus_guid']})

            if check:
                if inputs.guid:
                    if inputs.guid != check.guid:
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"Entry Already Exists.",
                            data=None)
                else:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Entry Already Exists.",
                        data=None)
            campus = await get_redis_data('campuses', c_input['campus_guid'])
            c_input['campus_name'] = campus['code']
            values = DispensingZoneIn(**c_input)
            register = await DispensingZoneBase.save_records([values], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Dispensing Zone saved successful",
                        data=register)
