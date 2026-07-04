import asyncio
import random
from typing import List

import strawberry

from src.helpers.others import decode_base64, to_dict, url_to_base64
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_input import PaginationInput, ForwardStatusInput, ReportInput
from src.helpers.strawberry_types import PaginationNode, CreatedBy
from src.modules.receipt_reconciliation_items.inputs import ReceiptReconciliationItemIn
from src.modules.receipt_reconciliation_items.services import ReceiptReconciliationItemBase
from src.modules.receipt_reconciliations.inputs import ReceiptReconciliationIn, UpdateReceiptReconciliationIn, \
    UpdateReceiptReconciliationInput, UpdateReceiptReconciliationControlNumberIn
from src.modules.receipt_reconciliations.services import ReceiptReconciliationBase
from src.modules.receipt_reconciliations.types import ReceiptReconciliationNode
from src.modules.receipts.services import ReceiptBase
from src.modules.receipts.type import ReceiptNode
from src.modules.store_distribution_list.services import StoreDistributionListBase
from src.setup.redis import generate_serial_number, get_redis_data
from src.setup.security import Info, UserAuthExtension, LoginRequiredExtension
from src.utils.mino_utils import upload_file_to_mino, check_file_exists, generate_file_url
from src.modules.users.services import UserBase


@strawberry.type
class ReceiptReconciliationQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_RECEIPT_RECONCILIATIONS'])])
    async def get_receipt_reconciliations(self, pagination: PaginationInput, info: Info) -> \
            Response[PaginationNode[ReceiptReconciliationNode]]:
        try:
            if pagination.filter is not None:
                if pagination.filter.key == 'my':
                    pagination.filter.key = 'created_by'
                    pagination.filter.value = info.context.user.id
            where_content = {
                'campus': info.context.user.campus
            }
            if pagination.content is not None:
                where_content[pagination.content.key] = pagination.content.value
            data = await ReceiptReconciliationBase.get_multi_paginated(
                pagination=pagination,
                search_node=PaginationNode[ReceiptReconciliationNode],
                search_columns={'number'},
                relationships_to_join=[],
                where_content=where_content,
            )
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Retrieved successful",
            data=data
        )

    @strawberry.field(extensions=[UserAuthExtension(['GET_RECEIPT_RECONCILIATIONS'])])
    async def get_receipt_reconciliation_items(self, guid: str) -> \
            Response[List[ReceiptNode]]:
        try:
            recon = await ReceiptReconciliationBase.get(guid)
            if not recon:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Un defined Reconciliation",
                                data=None)
            items = await ReceiptReconciliationItemBase.reconciliation_items(recon.id)
            if items:
                user_ids = {getattr(item, "created_by", None) for item in items if
                            hasattr(item, "created_by") and item.created_by is not None}
                users_list = await UserBase.get_users_by_ids(list(user_ids))

                users_lookup = {user['id']: user for user in users_list}
                for item in items:
                    exists = await ReceiptReconciliationItemBase.is_exist({'receipt_id': item.id})
                    item.recon_status = True if exists else False
                    created_by_id = getattr(item, "created_by", None)
                    if created_by_id and created_by_id in users_lookup:
                        created_by_data = users_lookup[created_by_id]
                        if 'id' in created_by_data:
                            del created_by_data['id']
                        item.creator = CreatedBy(**created_by_data)

                return Response(
                    status=False,
                    code=ResponseCode.SUCCESS,
                    message="Successful",
                    data=items)

        except Exception as e:
            print(e)
            data = []
        return Response(
            status=False,
            code=ResponseCode.BAD_REQUEST,
            message="No Record Found",
            data=None
        )
    @strawberry.field(extensions=[LoginRequiredExtension()])
    async def get_document(self, document_url: str) -> Response[str]:
        try:
            url = generate_file_url(document_url)
            # requests.get inside url_to_base64 is blocking; run it in a thread
            return Response(status=True, code=ResponseCode.SUCCESS, message="document Url Retrieved",
                            data=await asyncio.to_thread(url_to_base64, url))
        except Exception as e:
            print(e)
            data = None
        return Response(status=False, code=ResponseCode.BAD_REQUEST, message="No Any record found found", data="")


@strawberry.type
class ReceiptReconciliationMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_UNRECONCILED_RECEIPT'])])
    async def register_unreconciled_receipts(self, inputs: ReportInput, info: Info) -> Response[None]:
        try:
            recon_date = inputs.start_date
            collection = await ReceiptBase.unreconciled(inputs, info.context.user.campus)
            if not collection:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="There is no any receipt available for reconciliation",
                                data=None)
            receipt_items = []

            amount = 0
            for item in collection:
                check_if_exist = await ReceiptReconciliationItemBase.is_exist({'receipt_id': item.id})
                if not check_if_exist:
                    amount += item.amount
                    receipt_items.append(ReceiptReconciliationItemIn(**{
                        'receipt_id': item.id,
                        'receipt_reconciliation_id': 0
                    }))
            if not receipt_items:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="All Receipt have been reconciled, Check them in approval",
                                data=None)

            # Check if there is any reconciliation added for the date
            check = await ReceiptReconciliationBase.is_exist(
                {'created_by': info.context.user.id, 'reconciliation_date': recon_date})
            if check and check.status != "Approved":
                for rec in receipt_items:
                    rec.receipt_reconciliation_id = check.id
                await ReceiptReconciliationItemBase.save_records(receipt_items, info)
                await ReceiptReconciliationBase.update(check, {"amount": check.amount + amount}, info)
            else:
                rec_data = ReceiptReconciliationIn(**{
                    "number": f"TEMP-{random.randint(10000, 99999)}",
                    "reconciliation_date": recon_date,
                    "status": "",
                    "amount": amount,
                    "campus": info.context.user.campus
                })
                save = await ReceiptReconciliationBase.save_records([rec_data], info)
                if save:
                    await ReceiptReconciliationBase.update(save,
                                                           {"number": await generate_serial_number('receipt-recon')},
                                                           info)
                    for rec in receipt_items:
                        rec.receipt_reconciliation_id = save.id
                    await ReceiptReconciliationItemBase.save_records(receipt_items, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS, message="Receipt Reconciliation Updated Successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_UNRECONCILED_RECEIPT'])])
    async def update_reconciliation(self, inputs: UpdateReceiptReconciliationInput, info: Info) -> Response[None]:
        update_info = []
        reconciliation = await ReceiptReconciliationBase.get(inputs.guid)
        if not reconciliation:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                            message="Invalid file format. Please upload a PDF file.")

        old_file = None
        decoded_file = None
        if inputs.document:
            decoded_file = decode_base64(inputs.document)
            if not isinstance(decoded_file, bytes):
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                message="Invalid file format or corrupted file.")
            if decoded_file:
                if decoded_file[:5] != b"%PDF-":
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                    message="Invalid file format. Please upload a PDF file.")
            filename = f"{inputs.guid}.pdf"
            reconciliation_folder = "reconciliations"
            file_path = f"{reconciliation_folder}/{filename}"
            old_file = reconciliation.document
            update_info.append(UpdateReceiptReconciliationIn(**{
                'guid': inputs.guid,
                'document': file_path,
                'control_number': inputs.control_number,
            }))
        else:
            update_info.append(UpdateReceiptReconciliationControlNumberIn(**{
                'guid': inputs.guid,
                'control_number': inputs.control_number,
            }))

        save = await ReceiptReconciliationBase.save_records(update_info, info)
        if save:
            filename = f"{inputs.guid}.pdf"
            reconciliation_folder = "reconciliations"
            file_path = f"{reconciliation_folder}/{filename}"
            content_type = "application/pdf"
            if old_file:
                check_file_exists(old_file, True)
            upload_file_to_mino(file_path, decoded_file, content_type)

        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Reconciliation Updated Successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['SUBMIT_RECONCILIATION'])])
    async def submit_reconciliation(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            reconciliation = await ReceiptReconciliationBase.get(inputs.guid)
            if not reconciliation:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                message="Unknown Reconciliation")
            if not reconciliation.document:
                return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                message="You must upload Payment Receipt")
            await ReceiptReconciliationBase.save_records([inputs], info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Reconciliation {inputs.status} successful",
                        data=None)

    @strawberry.field(extensions=[UserAuthExtension(['APPROVE_RECONCILIATION'])])
    async def approve_reconciliation(self, inputs: ForwardStatusInput, info: Info) -> Response[None]:
        try:
            if inputs.status != 'Approved' and inputs.reason is None:
                return Response(status=False, code=ResponseCode.BAD_REQUEST,
                                message="Please Provide Reason", data=None)
            save = await ReceiptReconciliationBase.save_records([inputs], info)
            if inputs.status == "Approved":
                # Check list of receipts
                recon_lists = await ReceiptReconciliationItemBase.is_exist({'receipt_reconciliation_id': save.id})
                if not recon_lists:
                    return Response(status=False, code=ResponseCode.BAD_REQUEST, data=None,
                                    message="There is no any receipt in this reconciliation.")
                for item in recon_lists:
                    await ReceiptBase.update(item.receipt, {'recon_status': True}, info)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e), data=None)
        return Response(status=True, code=ResponseCode.SUCCESS,
                        message=f"Reconciliation {inputs.status} successful",
                        data=None)
