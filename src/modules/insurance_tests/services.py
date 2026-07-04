from typing import List

from sqlalchemy import select

from src.models.insurance_tests import InsuranceTestModel
from src.modules import ModuleBase
from src.modules.insurance_tests.inputs import InsuranceTestInput
from src.setup.database import async_session_scope


class InsuranceTestService(ModuleBase[InsuranceTestModel, InsuranceTestInput, InsuranceTestInput]):
    @staticmethod
    async def get_insurance_test_guids(insurance_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(InsuranceTestModel).filter(
                InsuranceTestModel.id == insurance_id,
                InsuranceTestModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            items = result.scalars().all()
            if not items:
                return []
            return [item.guid for item in items]


InsuranceTestBase = InsuranceTestService(InsuranceTestModel)
