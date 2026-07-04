from src.models import LabTestDiseaseModel
from src.modules import ModuleBase
from src.modules.lab_test_deseases.inputs import LabTestDiseaseInput


class LabTestDisease(ModuleBase[LabTestDiseaseModel, LabTestDiseaseInput, LabTestDiseaseInput]):
    pass


LabTestDiseaseBase = LabTestDisease(LabTestDiseaseModel)
