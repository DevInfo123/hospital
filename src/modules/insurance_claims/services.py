from sqlalchemy import select

from src.models import InsuranceClaimModel
from src.modules import ModuleBase
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.setup.database import async_session_scope


class InsuranceClaimService(ModuleBase[InsuranceClaimModel, InsuranceClaimInput, InsuranceClaimInput]):
    pass


InsuranceClaimBase = InsuranceClaimService(InsuranceClaimModel)
