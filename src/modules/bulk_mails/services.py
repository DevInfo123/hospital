from src.models.bulk_mails import BulkMailModel
from src.modules import ModuleBase
from src.modules.bulk_mails.input import BulkMailInput


class BulkMailService(ModuleBase[BulkMailModel, BulkMailInput, BulkMailInput]):
    pass


BulkMailBase = BulkMailService(BulkMailModel)
