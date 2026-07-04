from datetime import datetime
from typing import Dict

from sqlalchemy import and_, select, func, case
from sqlalchemy.orm import aliased

from src.helpers.strawberry_input import ReportInput
from src.models import DispensingZoneStockModel, InventoryModel, InventoryRecordModel, PatientVisitingMedicationModel, \
    PatientVisitingLabTestModel, DosageModel, InsuranceModel, PatientVisitingModel
from src.modules import ModuleBase
from src.modules.campus_stores.services import CampusStoreBase
from src.modules.dispensing_zone_stocks.input import DispensingZoneStockIn
from src.modules.dispensing_zones.services import DispensingZoneBase
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_batch_list.services import InventoryBatchListBase
from src.modules.inventory_order_distributions.services import InventoryOrderDistributionBase
from src.modules.inventory_records.inputs import InventoryRecordInput
from src.modules.inventory_records.services import InventoryRecordBase
from src.modules.store_distribution_list.services import StoreDistributionListBase
from src.setup.database import async_session_scope
from src.setup.security import Info


class DispensingZoneStockService(ModuleBase[DispensingZoneStockModel, DispensingZoneStockIn, DispensingZoneStockIn]):
    @staticmethod
    async def receive_rabbitmq_inventory_dispensing(body: Dict):
        """
        Deducts inventory and updates balances for dispensing zones, campus
        stores, and inventory batches.

        Formerly the consumer side of the `dispensing-key` RabbitMQ self-loop
        (mhcs published to itself purely to decouple this from the
        request/response cycle). Call sites now wrap this in
        `asyncio.create_task(...)` to keep that same fire-and-forget timing.
        """
        try:
            if not body or 'data' not in body:
                print("Invalid or empty body")
                return

            inv_rec_input = []

            user = body['user']
            for data in body['data']:
                inventory_id = data['inventory_id']
                quantity = data['quantity']
                remaining_qty = quantity  # Start with the full requested quantity
                description = body.get('description')
                reference = body.get('reference')
                record_type = body.get('type')

                # --------- DISPENSING ZONE LOGIC ---------
                if 'dispensing_zone_guid' in body:
                    zone = await DispensingZoneBase.get(body['dispensing_zone_guid'])
                    dispensing_data = {"dispensing_zone_id": zone.id, "inventory_id": inventory_id}
                    dispensing_stock = await DispensingZoneStockBase.is_exist(dispensing_data)

                    if dispensing_stock and dispensing_stock.balance > 0:
                        deduct_qty = min(dispensing_stock.balance, remaining_qty)
                        updated_stock = await DispensingZoneStockBase.update_without_context(
                            dispensing_stock, {"balance": dispensing_stock.balance - deduct_qty}, user
                        )
                        inv_rec_input.append(InventoryRecordInput(**{
                            "inventory_id": inventory_id,
                            "description": description,
                            "type": record_type,
                            "quantity": quantity,  # ✅ Original requested quantity
                            "dispensing_id": zone.id,
                            "balance": updated_stock.balance,
                            "reference": reference
                        }))

                    # --------- DISTRIBUTIONS LOGIC ---------
                    if remaining_qty > 0:
                        distributions = await InventoryOrderDistributionBase.get_inventory_distribution(inventory_id, zone.id)
                        for distribution in distributions:
                            # Check available quantity before updating
                            available = min(distribution.balance, remaining_qty)

                            if available > 0:
                                # Update InventoryOrderDistribution first
                                dist_data = {
                                    'balance': distribution.balance - available,
                                }
                                await InventoryOrderDistributionBase.update_without_context(
                                    distribution, dist_data, user
                                )

                                # Deduct from the StoreDistributionList and InventoryBatchList
                                await StoreDistributionListBase.update_without_context(
                                    distribution.distribution_item,
                                    {"balance": distribution.distribution_item.balance - available},
                                    user
                                )
                                await InventoryBatchListBase.update_without_context(
                                    distribution.distribution_item.batch_list,
                                    {"balance": distribution.distribution_item.batch_list.balance - available},
                                    user
                                )
                                remaining_qty -= available  # Deduct inside the loop

                                # Exit if no remaining quantity
                                if remaining_qty <= 0:
                                    break

                # --------- CAMPUS STORE LOGIC ---------
                elif 'campus_store_guid' in body:
                    store = await CampusStoreBase.get(body['campus_store_guid'])
                    if store and store.balance > 0:
                        deduct_qty = min(store.balance, remaining_qty)
                        updated_store = await CampusStoreBase.update_without_context(
                            store, {"balance": store.balance - deduct_qty}, user
                        )
                        inv_rec_input.append(InventoryRecordInput(**{
                            "inventory_id": inventory_id,
                            "description": description,
                            "type": record_type,
                            "quantity": quantity,  # ✅ Original requested quantity
                            "campus_guid": store.campus_guid,
                            "balance": updated_store.balance,
                            "reference": reference
                        }))

                    # --------- DISTRIBUTIONS LOGIC ---------
                    if remaining_qty > 0:
                        distributions = await StoreDistributionListBase.all_inventory_distributions(inventory_id,
                                                                                                    store.campus_guid)
                        for distribution in distributions:
                            # Check available quantity before updating
                            available = min(distribution.balance, remaining_qty)

                            if available > 0:
                                # Update the StoreDistributionList
                                dist_data = {
                                    'balance': distribution.balance - available,
                                }
                                await StoreDistributionListBase.update_without_context(
                                    distribution, dist_data, user
                                )

                                # Deduct from the InventoryBatchList
                                await InventoryBatchListBase.update_without_context(
                                    distribution.batch_list,
                                    {"balance": distribution.batch_list.balance - available},
                                    user
                                )
                                remaining_qty -= available  # Deduct inside the loop

                                # Exit if no remaining quantity
                                if remaining_qty <= 0:
                                    break

                # --------- GENERAL INVENTORY LOGIC ---------
                elif 'inventory_guid' in body:
                    inventory = await InventoryBase.get(body['inventory_guid'])
                    if inventory and inventory.balance > 0:
                        deduct_qty = min(inventory.balance, remaining_qty)
                        updated_inventory = await InventoryBase.update_without_context(
                            inventory, {"balance": inventory.balance - deduct_qty}, user
                        )
                        inv_rec_input.append(InventoryRecordInput(**{
                            "inventory_id": inventory_id,
                            "description": description,
                            "type": record_type,
                            "quantity": quantity,  # ✅ Original requested quantity
                            "balance": updated_inventory.balance,
                            "reference": reference
                        }))

                    # --------- DISTRIBUTIONS LOGIC ---------
                    if remaining_qty > 0:
                        distributions = await InventoryBatchListBase.remained_inventory_batch_list(inventory_id)
                        for distribution in distributions:
                            # Check available quantity before updating
                            available = min(distribution.balance, remaining_qty)

                            if available > 0:
                                # Update the InventoryBatchList
                                dist_data = {
                                    'balance': distribution.balance - available,
                                }
                                await InventoryBatchListBase.update_without_context(
                                    distribution, dist_data, user
                                )
                                remaining_qty -= available  # Deduct inside the loop

                                # Exit if no remaining quantity
                                if remaining_qty <= 0:
                                    break

            # Save all inventory records
            if inv_rec_input:
                await InventoryRecordBase.save_records(inputs=inv_rec_input, user=user)

        except Exception as e:
            print(f"Error processing dispensing: {e}")

    @staticmethod
    async def receive_rabbitmq_restore_inventory_dispensing(body: Dict):
        """
        Process the incoming message and send a reply to the reply_to queue.
        Deducts inventory and updates balances for dispensing zones, campus stores, and inventory batches.
        """
        try:
            if not body or 'data' not in body:
                print("Invalid or empty body")
                # await message.nack(requeue=False)
                return

            inv_rec_input = []

            user = body['user']
            for data in body['data']:
                inventory_id = data['inventory_id']
                quantity = data['quantity']
                remaining_qty = quantity  # Start with the full requested quantity
                user = body['user']
                description = body.get('description')
                reference = body.get('reference')
                record_type = body.get('type')

                # --------- DISPENSING ZONE LOGIC ---------
                if 'dispensing_zone_guid' in body:
                    zone = await DispensingZoneBase.get(body['dispensing_zone_guid'])
                    dispensing_data = {"dispensing_zone_id": zone.id, "inventory_id": inventory_id}
                    dispensing_stock = await DispensingZoneStockBase.is_exist(dispensing_data)

                    if dispensing_stock:
                        # Restore quantity to dispensing zone stock
                        updated_balance = dispensing_stock.balance + quantity
                        await DispensingZoneStockBase.update_without_context(
                            dispensing_stock, {"balance": updated_balance}, user
                        )
                        inv_rec_input.append(InventoryRecordInput(**{
                            "inventory_id": inventory_id,
                            "description": description,
                            "type": record_type,
                            "quantity": quantity,  # ✅ Original requested quantity
                            "dispensing_id": zone.id,
                            "balance": dispensing_stock.balance,
                            "reference": reference
                        }))

                        # Restore distributed quantities
                        distributions = await InventoryOrderDistributionBase.get_inventory_distribution_for_restore(inventory_id,
                                                                                                        zone.id)

                        for distribution in distributions:
                            if remaining_qty <= 0:
                                break

                            provided = distribution.order_item.quantity_provided
                            current_balance = distribution.balance

                            # Skip if untouched
                            if current_balance == provided:
                                continue

                            # Calculate how much can be restored
                            max_possible_restore = provided - current_balance
                            restore_qty = min(max_possible_restore, remaining_qty)

                            if restore_qty > 0:
                                # Update distribution balance
                                await InventoryOrderDistributionBase.update_without_context(
                                    distribution, {'balance': current_balance + restore_qty}, user
                                )

                                # Also restore StoreDistributionList
                                await StoreDistributionListBase.update_without_context(
                                    distribution.distribution_item,
                                    {'balance': distribution.distribution_item.balance + restore_qty},
                                    user
                                )

                                # And restore InventoryBatchList
                                await InventoryBatchListBase.update_without_context(
                                    distribution.distribution_item.batch_list,
                                    {'balance': distribution.distribution_item.batch_list.balance + restore_qty},
                                    user
                                )

                                remaining_qty -= restore_qty
            # Save all inventory records
            if inv_rec_input:
                await InventoryRecordBase.save_records(inputs=inv_rec_input, user=user)

            # await message.ack()

        except Exception as e:
            print(f"Error during processing incoming message: {e}")
            # await message.nack(requeue=True)


    @staticmethod
    async def dispensing_zone_stock_summary(inputs: ReportInput):
        async with async_session_scope() as session:
            inv = aliased(InventoryModel)
            zone = aliased(DispensingZoneStockModel)
            inv_rec = aliased(InventoryRecordModel)
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                          microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(
                    inv.guid,
                    func.coalesce(func.sum(case((inv_rec.type == "R", inv_rec.quantity))), 0).label(
                        "received"),
                    func.coalesce(func.sum(case((inv_rec.type == "D", inv_rec.quantity))), 0).label(
                        "dispensed"),
                    func.coalesce(func.sum(case((inv_rec.type == "T", inv_rec.quantity))), 0).label(
                        "transferred"),
                    func.coalesce(func.sum(case((inv_rec.type == "A", inv_rec.quantity))), 0).label(
                        "adjusted"),
                    func.max(zone.balance).label("balance"),  # Ensure balance is aggregated
                    func.max(inv.name).label("name"),  # Ensure balance is aggregated
                )
                .select_from(inv_rec)
                .join(inv, inv_rec.inventory_id == inv.id)
                .join(zone, and_(                                           
                    zone.inventory_id == inv.id,
                    zone.dispensing_zone_id == inputs.filter.value))          
                .where(
                    inv_rec.created_at.between(inputs.start_date, inputs.end_date),
                    inv.is_deleted.is_(False),
                    inv_rec.is_deleted.is_(False),
                    inv_rec.dispensing_id == inputs.filter.value,
                )
                .group_by(inv.guid)
            )
            result = await session.execute(stmt)
            records = result.all()
            return records

    @staticmethod
    async def dispensing_zone_stock_summary_schedule(inputs: ReportInput):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            # Query
            stmt = select(InventoryRecordModel).where(
                InventoryRecordModel.created_at.between(inputs.start_date, inputs.end_date),
                InventoryRecordModel.is_deleted.is_(False),
                InventoryRecordModel.inventory_id == inputs.guid,
                InventoryRecordModel.dispensing_id == inputs.filter.value,
            ).order_by(InventoryRecordModel.id.asc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

    @staticmethod
    async def dispensing_zone_stock_summary_schedule_medications(inputs: ReportInput, referenced_campus: str | None = None):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            # Query
            stmt = select(PatientVisitingMedicationModel).where(
                PatientVisitingMedicationModel.created_at.between(inputs.start_date, inputs.end_date),
                PatientVisitingMedicationModel.is_deleted.is_(False),
                PatientVisitingMedicationModel.status.is_(True),
                PatientVisitingMedicationModel.campus_reference == referenced_campus,
            ).order_by(PatientVisitingMedicationModel.created_at.desc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts
        
    @staticmethod
    async def get_by(**kwargs):
        async with async_session_scope() as session:
            query = select(DispensingZoneStockModel).filter_by(**kwargs)
            result = await session.execute(query)
            return result.scalars().first()

    @staticmethod
    async def get_top_10_usage(inputs: ReportInput, referenced_campus: str | None = None):
        async with async_session_scope() as session:
            # Parse start and end dates safely
            start_date = inputs.start_date if isinstance(inputs.start_date, datetime) else datetime.strptime(
                inputs.start_date, "%Y-%m-%d")
            end_date = inputs.end_date if isinstance(inputs.end_date, datetime) else datetime.strptime(inputs.end_date,
                                                                                                       "%Y-%m-%d")

            start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)

            stmt = (
                select(
                    InventoryBase.model.name.label("medicine_name"),
                    func.sum(
                        func.coalesce(
                            func.nullif(PatientVisitingMedicationModel.balance_dispensed, 0),
                            PatientVisitingMedicationModel.quantity
                        )
                    ).label("total_usage")
                )
                .join(InventoryBase.model, InventoryBase.model.id == PatientVisitingMedicationModel.inventory_id)
                .where(
                    PatientVisitingMedicationModel.created_at.between(start_date, end_date),
                    PatientVisitingMedicationModel.is_deleted.is_(False),
                    PatientVisitingMedicationModel.status.is_(True),
                    PatientVisitingMedicationModel.campus_reference == referenced_campus,
                )
                .group_by(InventoryBase.model.name)
                .order_by(
                    func.sum(
                        func.coalesce(
                            func.nullif(PatientVisitingMedicationModel.balance_dispensed, 0),
                            PatientVisitingMedicationModel.quantity
                        )
                    ).desc()
                )
                # .limit(10)
            )

            result = await session.execute(stmt)
            return result.all()

    @staticmethod
    async def dispensing_zone_stock_summary_schedule_laboratory_unattended(inputs: ReportInput):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            # Query
            stmt = select(PatientVisitingLabTestModel).where(
                PatientVisitingLabTestModel.created_at.between(inputs.start_date, inputs.end_date),
                PatientVisitingLabTestModel.is_deleted.is_(False),
                PatientVisitingLabTestModel.status.is_(False),
                PatientVisitingLabTestModel.campus_reference == inputs.campus,
            ).order_by(PatientVisitingLabTestModel.created_at.desc())
            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

    @staticmethod
    async def exceed_patient_dosage(inputs: ReportInput):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)

            # Query
            stmt = (
                select(PatientVisitingMedicationModel)
                # join dosage
                .join(DosageModel, PatientVisitingMedicationModel.dosage)
                # join visiting
                .join(PatientVisitingModel, PatientVisitingMedicationModel.visiting)
                # join insurance
                .join(InsuranceModel, PatientVisitingModel.insurance)
                .where(
                    PatientVisitingMedicationModel.created_at.between(
                        inputs.start_date, inputs.end_date
                    ),
                    PatientVisitingMedicationModel.is_deleted.is_(False),
                    PatientVisitingMedicationModel.status.is_(True),

                    PatientVisitingMedicationModel.balance_dispensed.isnot(None),
                    PatientVisitingMedicationModel.balance_dispensed >
                    DosageModel.quantity,

                    InsuranceModel.code != "CASH"
                )
                .order_by(PatientVisitingMedicationModel.created_at.desc())
            )

            result = await session.execute(stmt)
            receipts = [row[0] for row in result.all()]  # Extract ReceiptModel from tuples
            return receipts

    @staticmethod
    async def dispensing_people_insurance_summary(inputs: ReportInput):
        async with async_session_scope() as session:
            # inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
            #                                                                              microsecond=0)
            # inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
            #                                                                          microsecond=999999)
            stmt = (
                select(
                    PatientVisitingMedicationModel.updated_by.label("user_id"),
                    InsuranceModel.code.label("insurance"),
                    func.sum(
                        PatientVisitingMedicationModel.balance_dispensed
                        - DosageModel.quantity
                    ).label("exceeded")
                )
                .join(DosageModel, PatientVisitingMedicationModel.dosage)
                .join(PatientVisitingModel, PatientVisitingMedicationModel.visiting)
                .join(InsuranceModel, PatientVisitingModel.insurance)
                .where(
                    # PatientVisitingMedicationModel.created_at.between(
                    #     inputs.start_date, inputs.end_date
                    # ),
                    PatientVisitingMedicationModel.is_deleted.is_(False),
                    PatientVisitingMedicationModel.status.is_(True),
                    PatientVisitingMedicationModel.balance_dispensed.isnot(None),
                    PatientVisitingMedicationModel.balance_dispensed > DosageModel.quantity,
                    InsuranceModel.code != "CASH",
                )
                .group_by(
                    PatientVisitingMedicationModel.updated_by,
                    InsuranceModel.code
                )
            )

            result = await session.execute(stmt)
            return result.mappings().all()


DispensingZoneStockBase = DispensingZoneStockService(DispensingZoneStockModel)
MedicationDispensingZoneBase = DispensingZoneStockService(PatientVisitingMedicationModel)
LaboratoryDispensingZoneBase = DispensingZoneStockService(PatientVisitingLabTestModel)
