from typing import List

import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.chain_of_approval_logs.services import WorkflowProcessLogBase
from src.modules.chain_of_approval_logs.types import ProcessLogsNode
from src.setup.security import LoginRequiredExtension


@strawberry.type
class ProcessLogsQuery:
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_process_logs(self, process: str) -> Response[List[ProcessLogsNode]]:
        try:
            data = await WorkflowProcessLogBase.is_exist(query={'process': process}, return_one=False,
                                                         sort_by=("id", "asc"), with_creator=True)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)
