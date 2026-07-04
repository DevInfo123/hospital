from src.models import InvoiceItemsModel, InvoiceModel
from src.modules import ModuleBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.setup.database import async_session_scope
from sqlalchemy import select

class InvoiceService(ModuleBase[InvoiceItemsModel, InvoiceItemInput, InvoiceItemInput]):
    @staticmethod
    async def get_invoice_item_by_reference(visiting_id: int, reference: str):
        async with async_session_scope() as session:
            stmt = select(InvoiceItemsModel).join(InvoiceModel, InvoiceItemsModel.invoice_id == InvoiceModel.id).filter(
                InvoiceItemsModel.reference == reference,
                InvoiceModel.patient_visiting_id == visiting_id,
                InvoiceModel.is_deleted.is_(False), InvoiceItemsModel.is_deleted.is_(False))
            stmt.order_by(InvoiceItemsModel.id.desc()).limit(1)
            result = await session.execute(stmt)
            results = result.scalars().all()
            if not results:
                return None
            return results[0]


InvoiceItemBase = InvoiceService(InvoiceItemsModel)
