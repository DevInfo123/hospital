from datetime import datetime

from sqlalchemy import select, func
from copy import copy
from src.helpers.strawberry_input import ReportInput
from src.helpers.strawberry_types import CreatedBy
from src.models import ReceiptModel, InvoiceModel
from src.modules import ModuleBase
from src.modules.receipt_reconciliation_items.services import ReceiptReconciliationItemBase
from src.modules.receipts.input import ReceiptInput
from src.setup.database import async_session_scope


class ReceiptService(ModuleBase[ReceiptModel, ReceiptInput, ReceiptInput]):
    @staticmethod
    async def collection_report(inputs: ReportInput, created_by: int = None):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(
                    InvoiceModel.name,
                    func.sum(ReceiptModel.amount).label("amount")
                )
                .join(InvoiceModel, ReceiptModel.invoice_id == InvoiceModel.id)  # Adjust FK accordingly
                .where(
                    ReceiptModel.created_at.between(inputs.start_date, inputs.end_date),
                    ReceiptModel.is_deleted.is_(False),
                    InvoiceModel.is_deleted.is_(False)
                )
                .group_by(InvoiceModel.name)
            )

            if created_by is not None:
                stmt = stmt.where(ReceiptModel.created_by == created_by)

            if inputs.campus is not None:
                stmt = stmt.where(ReceiptModel.campus == inputs.campus)

            result = await session.execute(stmt)
            return result.all()

    @staticmethod
    async def collection_report_schedule(inputs: ReportInput, created_by: int = None):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(ReceiptModel)
                .join(InvoiceModel, ReceiptModel.invoice_id == InvoiceModel.id)  # Adjust FK accordingly
                .where(
                    ReceiptModel.created_at.between(inputs.start_date, inputs.end_date),
                    ReceiptModel.is_deleted.is_(False),
                    InvoiceModel.is_deleted.is_(False),
                    InvoiceModel.name == inputs.filter.value
                )
            )

            if created_by is not None:
                stmt = stmt.where(ReceiptModel.created_by == created_by)
            stmt = stmt.order_by(ReceiptModel.created_at.asc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

    @staticmethod
    async def unreconciled(inputs: ReportInput, campus: str):
        async with async_session_scope() as session:
            end_date = inputs.start_date
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                              microsecond=999999)

            stmt = select(ReceiptModel).filter(
                ReceiptModel.is_deleted.is_(False),
                ReceiptModel.recon_status.is_(False),
                ReceiptModel.campus == campus,
                ReceiptModel.created_at.between(inputs.start_date, inputs.end_date),
            )
            stmt = stmt.order_by(ReceiptModel.created_at.asc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract first element from each tuple
            return receipts

    @staticmethod
    async def collected_receipts(inputs: ReportInput):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = select(ReceiptModel).where(
                    ReceiptModel.created_at.between(inputs.start_date, inputs.end_date),
                    ReceiptModel.is_deleted.is_(False),
                    ReceiptModel.campus == inputs.campus,
            )
            #
            # if created_by is not None:
            #     stmt = stmt.where(ReceiptModel.created_by == created_by)
            stmt = stmt.order_by(ReceiptModel.created_at.asc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

ReceiptBase = ReceiptService(ReceiptModel)
