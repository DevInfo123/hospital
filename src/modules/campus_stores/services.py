from src.models import CampusStoreModel
from src.modules import ModuleBase
from src.modules.campus_stores.input import CampusStoreIn


class CampusStoreService(ModuleBase[CampusStoreModel, CampusStoreIn, CampusStoreIn]):
    pass


CampusStoreBase = CampusStoreService(CampusStoreModel)
