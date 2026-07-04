import random
from typing import List

import strawberry

from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.inventories.services import InventoryBase
from src.modules.lab_test_inventory_with_same_usage.inputs import LabTestInventoryWithSameUsageInput, \
    LabTestInventoryWithSameUsageIn
from src.modules.lab_test_inventory_with_same_usage.services import LabTestInventoryWithSameUsageBase
from src.modules.lab_test_inventory_with_same_usage.types import LabTestInventoryWithSameUsageNode
from src.modules.lab_tests.services import LabTestBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class LabTestInventoryWithSameUsageQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TEST_INVENTORY_WITH_SAME_USAGES'])])
    async def get_lab_test_inventory_with_same_usages(self, pagination: PaginationInput) -> \
            Response[PaginationNode[LabTestInventoryWithSameUsageNode]]:
        try:
            data = await LabTestInventoryWithSameUsageBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[LabTestInventoryWithSameUsageNode],
                search_columns={'priority_inventory.name'},
                relationships_to_join=['priority_inventory']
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_LAB_TEST_INVENTORY_WITH_SAME_USAGES'])])
    async def get_lab_test_inventory_with_same_usage(self, guid: str) -> Response[LabTestInventoryWithSameUsageNode]:
        try:
            data = await LabTestInventoryWithSameUsageBase.get(guid)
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
class LabTestInventoryWithSameUsageMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_LAB_TEST_INVENTORY_WITH_SAME_USAGE'])])
    async def add_lab_test_inventory_with_same_usage(self, inputs: LabTestInventoryWithSameUsageInput, info: Info) -> \
            Response[None]:
        try:
            d_input = inputs.__dict__
            if d_input['priority_inventory_guid'] == d_input['same_inventory_guid']:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Similar material not allowed",
                                data=None)
            inventory = await InventoryBase.get(d_input['priority_inventory_guid'])
            if not inventory:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Unknown priority material",
                                data=None)

            same_inventory = await InventoryBase.get(d_input['same_inventory_guid'])
            if not same_inventory:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Unknown same inventory",
                                data=None)
            del d_input['priority_inventory_guid']
            d_input['priority_inventory_id'] = inventory.id
            del d_input['same_inventory_guid']
            d_input['same_inventory_id'] = same_inventory.id
            check = await LabTestInventoryWithSameUsageBase.is_exist({"same_inventory_id": same_inventory.id,
                                                                      "priority_inventory_id": inventory.id})
            if check:
                if inputs.guid is not None:
                    if check.guid != inputs.guid:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                        message="Entry Already Exist",
                                        data=None)
            check = await LabTestInventoryWithSameUsageBase.is_exist({"same_inventory_id": same_inventory.id})
            if check:
                if inputs.guid is not None:
                    if check.guid != inputs.guid:
                        return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                        message=f"Same material {same_inventory.name} Already Exist",
                                        data=None)
            await LabTestInventoryWithSameUsageBase.save_records([LabTestInventoryWithSameUsageIn(**d_input)], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Same Lab Test Inventory Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_LAB_TEST_INVENTORY_WITH_SAME_USAGE'])])
    async def delete_lab_test_inventory_with_same_usage(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await LabTestInventoryWithSameUsageBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await LabTestInventoryWithSameUsageBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Lab Test Inventory With same usage Deleted Successfully",
            data=None)
