from src.helpers.strawberry_input import MaritalStatusInput
from src.models.marital_statuses import MaritalStatusModel
from src.modules import ModuleBase


class MaritalStatusService(ModuleBase[MaritalStatusModel, MaritalStatusInput, MaritalStatusInput]):
    pass


MaritalStatusBase = MaritalStatusService(MaritalStatusModel)
