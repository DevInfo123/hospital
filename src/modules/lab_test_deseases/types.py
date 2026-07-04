import strawberry

from src.modules.diseases.type import DiseaseNode


@strawberry.type(description="Lab Test Disease Node")
class LabTestDiseaseNode:
    guid: str
    disease: DiseaseNode
