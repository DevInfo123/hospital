import json
from typing import Dict
from src.models import LabTestModel
from src.modules import ModuleBase
from src.modules.lab_tests.inputs import LabTestInput


class LabTestService(ModuleBase[LabTestModel, LabTestInput, LabTestInput]):
    pass


LabTestBase = LabTestService(LabTestModel)
