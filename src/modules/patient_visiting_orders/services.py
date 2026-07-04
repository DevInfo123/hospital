from typing import List

from sqlalchemy import select

from src.models import PatientVisitingOrderModel, PatientVisitingOrderItemsModel
from src.modules import ModuleBase
from src.modules.patient_visiting_orders.inputs import PatientVisitingOrderIn
from src.setup.database import async_session_scope


class PatientVisitingOrderService(ModuleBase[PatientVisitingOrderModel, PatientVisitingOrderIn, PatientVisitingOrderIn]):
    @staticmethod
    async def get_order_item_by_reference(visiting_id: int, reference: str):
        async with async_session_scope() as session:
            stmt = select(PatientVisitingOrderItemsModel).join(PatientVisitingOrderModel, PatientVisitingOrderItemsModel.order_id == PatientVisitingOrderModel.id).filter(
                PatientVisitingOrderItemsModel.reference == reference,
                PatientVisitingOrderModel.patient_visiting_id == visiting_id,
                PatientVisitingOrderModel.is_deleted.is_(False), PatientVisitingOrderItemsModel.is_deleted.is_(False))
            stmt.order_by(PatientVisitingOrderItemsModel.id.desc()).limit(1)
            result = await session.execute(stmt)
            results = result.scalars().all()
            if not results:
                return None
            return results[0]


PatientVisitingOrderBase = PatientVisitingOrderService(PatientVisitingOrderModel)
PatientVisitingOrderItemsBase = PatientVisitingOrderService(PatientVisitingOrderItemsModel)
