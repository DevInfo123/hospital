import random
from typing import List

import strawberry

from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.insurance_medical_supplies.inputs import InsuranceMedicalSupplyInput, InsuranceMedicalSupplyListIn, \
    InsuranceMedicalSupplyItemInput
from src.modules.insurance_medical_supplies.services import InsuranceMedicalSupplyBase
from src.modules.insurance_medical_supplies.types import InsuranceMedicalSupplyNode
from src.modules.insurances.services import InsuranceBase
from src.modules.medical_supplies.services import MedicalSupplyBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InsuranceMedicalSupplyQuery:
    # extensions = [UserAuthExtension(['GET_INSURANCE_MEDICAL_SUPPLIES'])]
    @strawberry.field(extensions = [UserAuthExtension(['GET_INSURANCE_MEDICAL_SUPPLIES'])])
    async def get_insurance_medical_supplies(self, pagination: PaginationInput) -> Response[PaginationNode[InsuranceMedicalSupplyNode]]:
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
            data = await InsuranceMedicalSupplyBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InsuranceMedicalSupplyNode],
                search_columns={'medical_supply.name'},
                relationships_to_join=['medical_supply']
            )
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE_MEDICAL_SUPPLY'])])
    async def get_insurance_medical_supply(self, guid: str) -> Response[InsuranceMedicalSupplyNode]:
        try:
            data = InsuranceMedicalSupplyBase.get(guid)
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
class InsuranceMedicalSupplyMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_MEDICAL_SUPPLY'])])
    async def add_insurance_medical_supply(self, inputs: InsuranceMedicalSupplyInput, info: Info) -> Response[None]:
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
            test_items = []
            for item in items:
                data = item.__dict__
                data['insurance_id'] = insurance.id
                test = await MedicalSupplyBase.get(data['medical_supply_guid'])
                if not test:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of medical supply are missing",
                                    data=None)

                data['medical_supply_id'] = test.id
                del data['medical_supply_guid']
                if data['guid'] is None:
                    if await InsuranceMedicalSupplyBase.is_exist({'insurance_id': data['insurance_id'],
                                                         'medical_supply_id': test.id}):
                        return Response(status=False,
                                        code=ResponseCode.BAD_REQUEST,
                                        message=f"{test.name} already exists to {insurance.name} Insurance",
                                        data=None)
                test_items.append(InsuranceMedicalSupplyListIn(**data))
            await InsuranceMedicalSupplyBase.save_records(test_items, info, {'medical_supply_id', 'insurance_id'})
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Medical Supply Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_MEDICAL_SUPPLY'])])
    async def update_insurance_medical_supply_item(self, inputs: InsuranceMedicalSupplyItemInput, info: Info) -> Response[None]:
        try:
            await InsuranceMedicalSupplyBase.save_records([inputs], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Insurance Medical Supply Item Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_INSURANCE_MEDICAL_SUPPLY_ITEM'])])
    async def delete_insurance_medical_supply_item(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await InsuranceMedicalSupplyBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await InsuranceMedicalSupplyBase.delete(data, info)
        except Exception as e:
            print(e)
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Insurance Medical Support Item Deleted Successfully",
            data=None)
