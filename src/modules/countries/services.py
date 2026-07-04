from src.helpers.strawberry_input import CountryInput
from src.models.countries import CountryModel
from src.modules import ModuleBase


class CountryService(ModuleBase[CountryModel, CountryInput, CountryInput]):
    pass


CountryBase = CountryService(CountryModel)
