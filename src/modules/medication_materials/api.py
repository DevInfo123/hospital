import strawberry
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.modules.inventories.services import InventoryBase
from src.modules.medication_materials.inputs import MedicationMaterialInput, MedicationMaterialIn
from src.modules.medication_materials.services import MedicationMaterialBase
from src.modules.medication_materials.types import MedicationMaterialNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class MedicationMaterialQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_MEDICATION_MATERIALS'])])
    async def get_medication_materials(self, pagination: PaginationInput) -> (
            Response)[PaginationNode[MedicationMaterialNode]]:
        try:
            if pagination.filter and pagination.filter.key and pagination.filter.key == 'inventory_guid':
                inventory = await InventoryBase.get(pagination.filter.value)
                if not inventory:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Unknown Inventory",
                        data=None
                    )
            else:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Inventory not passed",
                    data=None
                )
            pagination.filter.key = 'inventory_id'
            pagination.filter.value = inventory.id
            result = MedicationMaterialBase.get_multi_paginated(pagination=pagination,
                                                                search_columns=['material.name'],
                                                                search_node=PaginationNode[MedicationMaterialNode],
                                                                relationships_to_join=['material'])
        except Exception as e:
            print(e)
            result = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=result)

    @strawberry.field(extensions=[UserAuthExtension(['GET_MEDICATION_MATERIALS'])])
    async def get_medication_material(self, guid: str) -> Response[MedicationMaterialNode]:
        try:
            data = await MedicationMaterialBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class MedicationMaterialMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_MEDICATION_MATERIAL'])])
    async def register_medication_material(self, inputs: MedicationMaterialInput, info: Info) -> Response[MedicationMaterialNode]:
        try:
            c_input = inputs.__dict__

            if inputs.inventory_guid == inputs.material_guid:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Medication and Material should not be the same",
                    data=None)

            inventory = await InventoryBase.get(c_input['inventory_guid'])
            if not inventory:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Inventory does not exist",
                    data=None)

            c_input['inventory_id'] = inventory.id
            del c_input['inventory_guid']

            material = await InventoryBase.get(c_input['material_guid'])
            if not material:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Material does not exist",
                    data=None)

            c_input['material_id'] = material.id
            del c_input['material_guid']

            check_data = {
                'material_id': c_input['material_id'],
                'inventory_id': c_input['inventory_id'],
            }
            is_exist = await MedicationMaterialBase.is_exist(check_data)
            if is_exist:
                if is_exist.guid != c_input['guid']:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message=f"Entry  already Exist",
                        data=None)

            values = MedicationMaterialIn(**c_input)
            data = await MedicationMaterialBase.save_records([values], info)
            return Response(status=True, code=ResponseCode.SUCCESS, message="Medication Material Saved Successfully",
                            data=data)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_MEDICATION_MATERIAL'])])
    async def delete_medication_material(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await MedicationMaterialBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await MedicationMaterialBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Item Deleted Successfully",
            data=None)
