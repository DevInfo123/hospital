import strawberry
from src.helpers.response import ResponseData, Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, PaginationNode
from src.modules.campus_stores.services import CampusStoreBase
from src.modules.campus_stores.type import CampusStoreInventoryNode
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class CampusStoreQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_CAMPUS_STORE_INVENTORIES'])])
    async def get_campus_store_inventories(self, pagination: PaginationInput, info: Info) -> Response[PaginationNode[CampusStoreInventoryNode]]:
        try:
            search_columns = ['inventory.name']  # define search column here
            where_content = {
                "campus_guid": info.context.user.campus,
            }

            data = await CampusStoreBase.get_multi_paginated(
                pagination=pagination,
                search_columns=search_columns,
                search_node=PaginationNode[CampusStoreInventoryNode],
                relationships_to_join=["inventory"],  # Add any necessary relationships to join
                fields_to_load=[],  # Specify the fields to load
                where_content=where_content,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(status=True, code=ResponseCode.SUCCESS, message="Success",
                        data=data)

    @strawberry.field(extensions=[UserAuthExtension(['GET_CAMPUS_STORE_INVENTORY'])])
    async def get_campus_store_inventory(self, guid: str) -> Response[CampusStoreInventoryNode]:
        try:
            data = await CampusStoreBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(status=True, code=ResponseCode.SUCCESS, message="Success",
                        data=data)
