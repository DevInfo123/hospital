from src.models import ReferralTypeModel
from src.modules import ModuleBase
from src.modules.referral_types.input import ReferralTypeInput


class ReferralTypeService(ModuleBase[ReferralTypeModel, ReferralTypeInput, ReferralTypeInput]):
    pass


ReferralTypeBase = ReferralTypeService(ReferralTypeModel)
