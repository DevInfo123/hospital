from src.models.dispensing_zones import DispensingZoneModel
from src.modules import ModuleBase
from src.modules.dispensing_zones.inputs import DispensingZoneInput


class DispensingZoneService(ModuleBase[DispensingZoneModel, DispensingZoneInput, DispensingZoneInput]):
    pass


DispensingZoneBase = DispensingZoneService(DispensingZoneModel)
