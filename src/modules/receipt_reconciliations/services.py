from src.models import ReceiptReconciliationModel
from src.modules import ModuleBase
from src.modules.receipt_reconciliations.inputs import ReceiptReconciliationInput


class ReceiptReconciliationService(ModuleBase[ReceiptReconciliationModel, ReceiptReconciliationInput, ReceiptReconciliationInput]):
    pass


ReceiptReconciliationBase = ReceiptReconciliationService(ReceiptReconciliationModel)
