from typing import List

from sqlalchemy import select

from src.models import LabTestInventoryWithSameUsageModel
from src.modules import ModuleBase
from src.modules.lab_test_inventory_with_same_usage.inputs import LabTestInventoryWithSameUsageInput
from src.setup.database import async_session_scope


class LabTestInventoryWithSameUsageService(ModuleBase[LabTestInventoryWithSameUsageModel, LabTestInventoryWithSameUsageInput, LabTestInventoryWithSameUsageInput]):
    pass


LabTestInventoryWithSameUsageBase = LabTestInventoryWithSameUsageService(LabTestInventoryWithSameUsageModel)
