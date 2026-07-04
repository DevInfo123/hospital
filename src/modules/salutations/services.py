from src.helpers.strawberry_input import SalutationInput
from src.models import SalutationModel
from src.modules import ModuleBase


class SalutationService(ModuleBase[SalutationModel, SalutationInput, SalutationInput]):
    pass


SalutationBase = SalutationService(SalutationModel)
