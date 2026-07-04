import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.models.inventories import InventoryType
from src.modules.inventories.inputs import InventoryInput, InventoryIn
from src.modules.inventories.services import InventoryBase
from src.modules.inventories.types import InventoryNode
from src.modules.measure_units.services import MeasureUnitBase
from src.setup.security import Info, LoginRequiredExtension, UserAuthExtension


@strawberry.type
class InventoryQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORIES'])])
    async def get_inventories(self, pagination: PaginationInput) -> Response[PaginationNode[InventoryNode]]:
        try:
            where_content = {}
            if pagination.content is not None:
                if pagination.content.key in ['is_reusable', 'require_material']:
                    pagination.content.value = True if pagination.content.value == 'True' else False
                where_content[pagination.content.key] = pagination.content.value
            data = await InventoryBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InventoryNode],
                search_columns={'name', 'measure_unit.name', 'measure_unit.code'},
                relationships_to_join=["measure_unit"],
                where_content=where_content,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Inventory Retrieved Successfully",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_INVENTORY'])])
    async def get_inventory(self, guid: str) -> Response[InventoryNode]:
        try:
            data = InventoryBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Inventory Retrieved Successfully",
            data=data
        )


@strawberry.type
class InventoryMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_INVENTORY'])])
    async def register_inventory(self, inputs: InventoryInput, info: Info) -> Response[InventoryNode]:
        try:
            c_input = inputs.__dict__
            # check campus
            unit = await MeasureUnitBase.get(c_input['measure_unit_guid'])
            if not unit:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Measure unit does not exist",
                    data=None)

            c_input['measure_unit_id'] = unit.id
            del c_input['measure_unit_guid']
            allowed_types = [item.value for item in InventoryType]
            if c_input['type'] not in allowed_types:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Invalid item type: {inputs.type}. Must be one of {allowed_types}.",
                    data=None)
            values = InventoryIn(**c_input)
            register = await InventoryBase.save_records([values], info, {'name'})
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Inventory saved successful", data=register)
