from src.models.insurances import InsuranceModel
from src.modules import ModuleBase
from src.modules.insurances.input import InsuranceInput


class InsuranceService(ModuleBase[InsuranceModel, InsuranceInput, InsuranceInput]):
    pass


InsuranceBase = InsuranceService(InsuranceModel)
