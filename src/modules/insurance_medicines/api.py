import random
from typing import List

import strawberry

from src.helpers.others import to_dict
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.insurance_medicines.inputs import InsuranceMedicineInput, InsuranceMedicineListIn, \
    InsuranceMedicineItemInput
from src.modules.insurance_medicines.services import InsuranceMedicineBase
from src.modules.insurance_medicines.types import InsuranceMedicineNode
from src.modules.insurances.services import InsuranceBase
from src.modules.inventories.services import InventoryBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InsuranceMedicineQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE_MEDICINES'])])
    async def get_insurance_medicines(self, pagination: PaginationInput) ->\
            Response[PaginationNode[InsuranceMedicineNode]]:
        try:
            if not pagination.filter or pagination.filter.key == 'insurance_guid':
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Insurance is not defined",
                    data=None
                )
            insurance = await InsuranceBase.get(pagination.filter.value)
            if not insurance:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Invalid insurance",
                    data=None
                )
            pagination.filter.key = 'insurance_id'
            pagination.filter.value = insurance.id
            data = await InsuranceMedicineBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InsuranceMedicineNode],
                search_columns={'inventory.name'},
                relationships_to_join=['inventory']
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE_MEDICINE'])])
    async def get_insurance_medicine(self, guid: str) -> Response[InsuranceMedicineNode]:
        try:
            data = InsuranceMedicineBase.get(guid)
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
class InsuranceMedicineMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_MEDICINE'])])
    async def add_insurance_medicines(self, inputs: InsuranceMedicineInput, info: Info) -> Response[None]:
        try:
            d_input = inputs.__dict__
            insurance = await InsuranceBase.get(d_input['insurance_guid'])
            if not insurance:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Unknown insurance",
                                data=None)
            items = d_input['items']
            del d_input['items']
            if len(items) == 0:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Select At least one item",
                                data=None)
            inventory_items = []
            for item in items:
                data = item.__dict__
                data['insurance_id'] = insurance.id
                inventory = await InventoryBase.get(data['inventory_guid'])
                if not inventory:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of inventory are missing",
                                    data=None)

                data['inventory_id'] = inventory.id
                del data['inventory_guid']
                entry = await InsuranceMedicineBase.is_exist({'insurance_id': data['insurance_id'],
                                                     'inventory_id': inventory.id})
                if entry:
                    if data['guid'] is None:
                        return Response(status=False,
                                        code=ResponseCode.BAD_REQUEST,
                                        message=f"{inventory.name} already exists to {insurance.name} Insurance",
                                        data=None)
                    else:
                        if data['guid'] != entry:
                            return Response(status=False,
                                            code=ResponseCode.BAD_REQUEST,
                                            message=f"{inventory.name} already exists to {insurance.name} Insurance",
                                            data=None)
                inventory_items.append(InsuranceMedicineListIn(**data))
            await InsuranceMedicineBase.save_records(inventory_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Insurance Medicine Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_MEDICINE'])])
    async def update_insurance_medicine_item(self, inputs: InsuranceMedicineItemInput, info: Info) -> Response[None]:
        try:
            await InsuranceMedicineBase.save_records([inputs], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Insurance Medicine Item Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_INSURANCE_MEDICINE_ITEM'])])
    async def delete_insurance_medicine_item(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await InsuranceMedicineBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await InsuranceMedicineBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Insurance Medicine Item Deleted Successfully",
            data=None)
