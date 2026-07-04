from datetime import datetime

from src.helpers.strawberry_input import ReportInput
from src.models import InventoryModel, DispensingZoneStockModel, CampusStoreModel
from src.models.inventory_records import InventoryRecordModel
from src.modules import ModuleBase
from src.modules.inventory_records.inputs import InventoryRecordInput
from src.setup.database import async_session_scope
from sqlalchemy import and_, select, func, case
from sqlalchemy.orm import aliased


class InventoryRecordService(
    ModuleBase[InventoryRecordModel, InventoryRecordInput, InventoryRecordInput]
):
    @staticmethod
    async def inventory_record_summary(inputs: ReportInput):
        async with async_session_scope() as session:
            inv = aliased(InventoryModel)
            inv_rec = aliased(InventoryRecordModel)

            inputs.start_date = datetime.strptime(
                inputs.start_date, "%Y-%m-%d"
            ).replace(hour=0, minute=0, second=0, microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            # pick the pool, purely via ledger filters (no store/zone join => no doubling)
            if inputs.campus:
                if inputs.filter and inputs.filter.value not in [None, ""]:
                    scope = [inv_rec.dispensing_id == inputs.filter.value]  # one zone
                else:
                    scope = [
                        inv_rec.dispensing_id.is_(None),  # campus store
                        inv_rec.campus_guid == inputs.campus,
                    ]
            else:
                scope = [
                    inv_rec.campus_guid.is_(None),  # global / main store
                    inv_rec.dispensing_id.is_(None),
                ]

            in_window = and_(
                inv_rec.created_at >= inputs.start_date,
                inv_rec.created_at <= inputs.end_date,
            )
            before_window = inv_rec.created_at < inputs.start_date

            def flow(t):  # sum of one type, only inside the window
                return func.coalesce(
                    func.sum(
                        case(
                            (and_(in_window, inv_rec.type == t), inv_rec.quantity),
                            else_=0,
                        )
                    ),
                    0,
                )

            received = flow("R")
            dispensed = flow("D")
            adjusted = flow("A")
            transferred = flow("T")

            # net stock that existed before the window: receive adds, everything else removes
            opening = func.coalesce(
                func.sum(
                    case(
                        (and_(before_window, inv_rec.type == "R"), inv_rec.quantity),
                        (before_window, -inv_rec.quantity),
                        else_=0,
                    )
                ),
                0,
            )

            # closing is COMPUTED, so the report reconciles and matches the schedule report
            balance = (opening + received - dispensed - transferred - adjusted).label(
                "balance"
            )

            stmt = (
                select(
                    inv.guid,
                    received.label("received"),
                    dispensed.label("dispensed"),
                    adjusted.label("adjusted"),
                    transferred.label("transferred"),
                    balance,
                    func.max(inv.name).label("name"),
                )
                .select_from(inv_rec)
                .join(inv, inv_rec.inventory_id == inv.id)
                .where(inv.is_deleted.is_(False), inv_rec.is_deleted.is_(False), *scope)
                .group_by(inv.guid)
                .order_by(func.max(inv.name).asc()) 
            )
            result = await session.execute(stmt)
            return result.all()

    @staticmethod
    async def inventory_record_summary_schedule(inputs: ReportInput):
        async with async_session_scope() as session:
            # ---- parse the report window ----
            inputs.start_date = datetime.strptime(
                inputs.start_date, "%Y-%m-%d"
            ).replace(hour=0, minute=0, second=0, microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            # This is the part that was buggy: the campus-store branch was
            if inputs.campus:
                if inputs.filter and inputs.filter.value not in [None, ""]:
                    # campus + zone  => one specific zone's ledger
                    scope = [
                        InventoryRecordModel.inventory_id == inputs.guid,
                        InventoryRecordModel.dispensing_id == inputs.filter.value,
                    ]
                else:
                    # campus, no zone => the CAMPUS STORE
                    scope = [
                        InventoryRecordModel.inventory_id == inputs.guid,
                        InventoryRecordModel.campus_guid == inputs.campus,
                        InventoryRecordModel.dispensing_id.is_(None),
                    ]
            else:
                # no campus -> the global / main store
                scope = [
                    InventoryRecordModel.inventory_id == inputs.guid,
                    InventoryRecordModel.campus_guid.is_(None),
                    InventoryRecordModel.dispensing_id.is_(None),
                ]

            # filters that always apply, plus the pool scope chosen above
            common = [InventoryRecordModel.is_deleted.is_(False), *scope]

            # opening balance: net stock that existed BEFORE the window
            # A receive (+qty); dispense/transfer-out/adjust (-qty).
            # Summed in the DB so we don't load old rows into Python.
            delta = case(
                (InventoryRecordModel.type == "R", InventoryRecordModel.quantity),
                else_=-InventoryRecordModel.quantity,
            )
            opening = await session.scalar(
                select(func.coalesce(func.sum(delta), 0)).where(
                    *common,
                    InventoryRecordModel.created_at < inputs.start_date,
                )
            )

            rows = (
                (
                    await session.execute(
                        select(InventoryRecordModel)
                        .where(
                            *common,
                            InventoryRecordModel.created_at.between(
                                inputs.start_date, inputs.end_date
                            ),
                        )
                        .order_by(
                            InventoryRecordModel.created_at.asc(),
                            InventoryRecordModel.id.asc(),
                        )
                    )
                )
                .scalars()
                .all()
            )

            # We DO NOT trust the stored `balance` snapshot (that's where the
            running = opening or 0
            for r in rows:
                running += r.quantity if r.type == "R" else -r.quantity
                r.balance = running  # overwrite for display ONLY

            session.expunge_all()
            return rows  # Extract ReceiptModel from tuples

    @staticmethod
    async def get_current_stock(inputs: ReportInput):
        async with async_session_scope() as session:
            if inputs.campus:
                if inputs.filter and inputs.filter.value not in [None, ""]:
                    stmt = (
                        select(
                            InventoryModel.name.label("name"),
                            DispensingZoneStockModel.balance,
                        )
                        .join(
                            InventoryModel, DispensingZoneStockModel.inventory
                        )  # join via relationship
                        .where(
                            DispensingZoneStockModel.is_deleted.is_(False),
                            DispensingZoneStockModel.dispensing_zone_id
                            == inputs.filter.value,
                        )
                        .order_by(InventoryModel.name.asc())
                    )
                else:
                    stmt = (
                        select(
                            InventoryModel.name.label("name"), CampusStoreModel.balance
                        )
                        .join(
                            InventoryModel, CampusStoreModel.inventory
                        )  # join via relationship
                        .where(
                            CampusStoreModel.is_deleted.is_(False),
                            CampusStoreModel.campus_guid == inputs.campus,
                        )
                        .order_by(InventoryModel.name.asc())
                    )
            else:
                stmt = (
                    select(InventoryModel.name, InventoryModel.balance)
                    .where(
                        InventoryModel.is_deleted.is_(False),
                    )
                    .order_by(InventoryModel.name.asc())
                )
            result = await session.execute(stmt)
            records = result.all()
            return records


InventoryRecordBase = InventoryRecordService(InventoryRecordModel)
