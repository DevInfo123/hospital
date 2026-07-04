from sqlalchemy import select

from src.models import ReceiptModel
from src.models.receipt_reconciliation_items import ReceiptReconciliationItemModel
from src.modules import ModuleBase
from src.modules.receipt_reconciliation_items.inputs import ReceiptReconciliationItemIn
from src.setup.database import async_session_scope


class ReceiptReconciliationItemService(ModuleBase[ReceiptReconciliationItemModel, ReceiptReconciliationItemIn, ReceiptReconciliationItemIn]):
    @staticmethod
    async def reconciliation_items(recon_id: int):
        async with async_session_scope() as session:
            stmt = select(ReceiptReconciliationItemModel).where(
                ReceiptReconciliationItemModel.is_deleted.is_(False),
                ReceiptReconciliationItemModel.receipt_reconciliation_id == recon_id
            )
            stmt = stmt.order_by(ReceiptReconciliationItemModel.receipt_id.asc())
            result = await session.execute(stmt)
            # Extract only the 'receipt' attribute from each model instance
            receipts = [row[0].receipt for row in result.all()]
            return receipts


ReceiptReconciliationItemBase = ReceiptReconciliationItemService(ReceiptReconciliationItemModel)
