import random
from typing import List

import strawberry

from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.insurance_tests.inputs import InsuranceTestInput, InsuranceTestListIn, InsuranceTestItemInput
from src.modules.insurance_tests.services import InsuranceTestBase
from src.modules.insurance_tests.types import InsuranceTestNode
from src.modules.insurances.services import InsuranceBase
from src.modules.lab_tests.services import LabTestBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InsuranceTestQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE_TESTS'])])
    async def get_insurance_tests(self, pagination: PaginationInput) -> Response[PaginationNode[InsuranceTestNode]]:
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
            data = await InsuranceTestBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[InsuranceTestNode],
                search_columns={'lab_test.name'},
                relationships_to_join=['lab_test']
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

    @strawberry.field(extensions=[UserAuthExtension(['GET_INSURANCE_TESTS'])])
    async def get_insurance_test(self, guid: str) -> Response[InsuranceTestNode]:
        try:
            data = InsuranceTestBase.get(guid)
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
class InsuranceTestMutation:
    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_TESTS'])])
    async def add_insurance_tests(self, inputs: InsuranceTestInput, info: Info) -> Response[None]:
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
                test = await LabTestBase.get(data['lab_test_guid'])
                if not test:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                    message="Some of test are missing",
                                    data=None)

                data['lab_test_id'] = test.id
                del data['lab_test_guid']

                entry = await InsuranceTestBase.is_exist({'insurance_id': data['insurance_id'],
                                                     'lab_test_id': test.id})
                if entry:
                    if data['guid'] is None:
                        return Response(status=False,
                                        code=ResponseCode.BAD_REQUEST,
                                        message=f"{test.name} already exists to {insurance.name} Insurance",
                                        data=None)
                    else:
                        if data['guid'] != entry:
                            return Response(status=False,
                                            code=ResponseCode.BAD_REQUEST,
                                            message=f"{test.name} already exists to {insurance.name} Insurance",
                                            data=None)

                test_items.append(InsuranceTestListIn(**data))
            await InsuranceTestBase.save_records(test_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Test Saved successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['ADD_INSURANCE_TESTS'])])
    async def update_insurance_test_item(self, inputs: InsuranceTestItemInput, info: Info) -> Response[None]:
        try:
            await InsuranceTestBase.save_records([inputs], info)
        except Exception as e:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Insurance Test Item Saved successful", data=None)

    @strawberry.field(extensions=[UserAuthExtension(['DELETE_INSURANCE_TEST_ITEM'])])
    async def delete_insurance_test_item(self, guid: str, info: Info) -> Response[None]:
        try:
            data = await InsuranceTestBase.get(guid)
            if not data:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Content Not Found",
                    data=None)
            await InsuranceTestBase.delete(data, info)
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
            message="Insurance Test Item Deleted Successfully",
            data=None)
