from sqlalchemy import select

from src.models import InvoiceModel, PatientVisitingModel
from src.modules import ModuleBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.type import InvoiceNode
from src.setup.database import async_session_scope


class InvoiceService(ModuleBase[InvoiceModel, InvoiceInput, InvoiceInput]):
    @staticmethod
    async def get_patient_visiting_invoice_for_payment(patient_visiting_id: int) -> InvoiceNode:
        async with async_session_scope() as session:
            stmt = (
                select(InvoiceModel)
                .join(PatientVisitingModel, InvoiceModel.patient_visiting_id == PatientVisitingModel.id)
                .filter(PatientVisitingModel.id == patient_visiting_id,
                        InvoiceModel.is_full_paid == False, InvoiceModel.is_deleted.is_(False))
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        
    @staticmethod
    async def get_all_unpaid_invoices_by_visiting(patient_visiting_id: int) -> list[InvoiceModel]:
        async with async_session_scope() as session:
            stmt = (
                select(InvoiceModel)
                .filter(
                    InvoiceModel.patient_visiting_id == patient_visiting_id,
                    InvoiceModel.is_full_paid == False,
                    InvoiceModel.is_deleted.is_(False),
                )
            )
            result = await session.execute(stmt)
            return result.scalars().all()


InvoiceBase = InvoiceService(InvoiceModel)
