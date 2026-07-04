import random
from typing import List

import strawberry

from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.dispensing_zone_stocks.services import DispensingZoneStockBase
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.lab_test_inventories.inputs import (
    LabTestInventoryInput,
    LabTestInventoryListIn,
    LabTestInventoryItemInput,
)
from src.modules.lab_test_inventories.services import LabTestInventoryBase
from src.modules.lab_test_inventories.types import LabTestInventoryNode
from src.modules.lab_tests.services import LabTestBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class LabTestInventoryQuery:
    @strawberry.field(extensions=[UserAuthExtension(["GET_LAB_TEST_INVENTORIES"])])
    async def get_lab_test_inventories(
        self, pagination: PaginationInput, info: Info
    ) -> Response[PaginationNode[LabTestInventoryNode]]:
        try:
            if not pagination.filter or pagination.filter.key == "lab_test_guid":
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Lab Test is not defined",
                    data=None,
                )
            test = await LabTestBase.get(pagination.filter.value)
            if not test:
                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Invalid Lab Test",
                    data=None,
                )
            pagination.filter.key = "lab_test_id"
            pagination.filter.value = test.id
            data = await LabTestInventoryBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[LabTestInventoryNode],
                search_columns={"inventory.name"},
                relationships_to_join=["inventory"],
            )

            user = info.context.user
            # If data is not empty, pull dispensing zone balances
            if data and data.items:
                # Find the Laboratory dispensing zone (adjust as needed)
                lab_zone = await DispensingZoneBase.is_exist({"name": "Laboratory","campus_guid": user.campus})
                if lab_zone:
                    for item in data.items:
                        # Get the dispensing zone stock for each inventory
                        zone_stock = await DispensingZoneStockBase.get_by(
                            inventory_id=item.inventory.id,
                            dispensing_zone_id=lab_zone.id,
                        )
                        # Update the inventory balance with the dispensing zone balance if found
                        item.inventory.balance = zone_stock.balance if zone_stock else 0
                else:
                    print("Laboratory dispensing zone not found")

        except Exception as e:
            print(e)
            data = []
        print(f"info {info.context.user }")

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data,
        )

    @strawberry.field(extensions=[UserAuthExtension(["GET_LAB_TEST_INVENTORY"])])
    async def get_lab_test_inventory(self, guid: str) -> Response[LabTestInventoryNode]:
        try:
            data = LabTestInventoryBase.get(guid)
        except Exception as e:
            print(e)
            data = None
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved Successfully",
            data=data,
        )


@strawberry.type
class LabTestInventoryMutation:
    @strawberry.field(extensions=[UserAuthExtension(["ADD_LAB_TEST_INVENTORY"])])
    async def add_lab_test_inventories(
        self, inputs: LabTestInventoryInput, info: Info
    ) -> Response[None]:
        try:
            d_input = inputs.__dict__
            test = await LabTestBase.get(d_input["lab_test_guid"])
            if not test:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Lab Test",
                    data=None,
                )
            items = d_input["items"]
            del d_input["items"]
            if len(items) == 0:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Select At least one item",
                    data=None,
                )
            inventory_items = []
            for item in items:
                data = item.__dict__
                data["lab_test_id"] = test.id
                inventory = await InventoryBase.get(data["inventory_guid"])
                if not inventory:
                    return Response(
                        status=False,
                        code=ResponseCode.BAD_REQUEST,
                        message="Some of inventory are missing",
                        data=None,
                    )

                data["inventory_id"] = inventory.id
                del data["inventory_guid"]
                if data["guid"] is None:
                    if await LabTestInventoryBase.is_exist(
                        {
                            "lab_test_id": data["lab_test_id"],
                            "inventory_id": inventory.id,
                        }
                    ):
                        return Response(
                            status=False,
                            code=ResponseCode.BAD_REQUEST,
                            message=f"{inventory.name} already exists to {test.name} Insurance",
                            data=None,
                        )
                inventory_items.append(LabTestInventoryListIn(**data))
            await LabTestInventoryBase.save_records(inventory_items, info)
        except Exception as e:
            print(e)
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Lab Test Saved successful",
            data=None,
        )

    @strawberry.field(extensions=[UserAuthExtension(["ADD_LAB_TEST_INVENTORY"])])
    async def update_lab_test_inventory_item(
        self, inputs: LabTestInventoryItemInput, info: Info
    ) -> Response[None]:
        try:
            await LabTestInventoryBase.save_records([inputs], info)
        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Lab Test Item Saved successful",
            data=None,
        )

    @strawberry.field(
        extensions=[UserAuthExtension(["DELETE_LAB_TEST_INVENTORY_ITEM"])]
    )
    async def delete_lab_test_inventory_item(
        self, guid: str, info: Info
    ) -> Response[None]:
        try:
            data = await LabTestInventoryBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None,
                )
            await LabTestInventoryBase.delete(data, info)
        except Exception as e:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None
            )

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Lab Test Item Deleted Successfully",
            data=None,
        )
