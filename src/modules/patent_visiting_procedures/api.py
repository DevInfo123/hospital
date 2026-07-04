from typing import List

import strawberry
from src.helpers.response import Response, ResponseCode
from src.modules.insurance_claims.input import InsuranceClaimInput
from src.modules.insurance_claims.services import InsuranceClaimBase
from src.modules.insurance_medical_supplies.services import InsuranceMedicalSupplyBase
from src.modules.invoice_items.input import InvoiceItemInput
from src.modules.invoice_items.services import InvoiceItemBase
from src.modules.invoices.input import InvoiceInput
from src.modules.invoices.services import InvoiceBase
from src.modules.medical_supplies.services import MedicalSupplyBase
from src.modules.patent_visiting_procedures.inputs import PatientVisitingProcedureInput, \
    PatientVisitingProcedureReportIn, PatientVisitingProcedureReportInput, PatientVisitingProcedureIn
from src.modules.patent_visiting_procedures.services import PatientVisitingProcedureBase, \
    PatientVisitingProcedureReportBase
from src.modules.patent_visiting_procedures.types import PatientVisitingProcedureNode
from src.modules.patient_file_movements.inputs import PatientFileMovementIn
from src.modules.patient_file_movements.services import PatientFileMovementBase
from src.modules.patient_visitings.services import PatientVisitingBase
from src.modules.working_performances.services import WorkingPerformanceBase
from src.setup.redis import generate_serial_number
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class PatientVisitingProcedureQuery:
    @strawberry.field(extensions=[UserAuthExtension(['GET_PATIENT_VISITING_PROCEDURES'])])
    async def get_visiting_procedures(self, visiting_guid: str) -> Response[List[PatientVisitingProcedureNode]]:
        try:
            visiting = await PatientVisitingBase.get(visiting_guid)
            if visiting is None:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Visiting is not Valid",
                    data=None)
            results = await PatientVisitingProcedureBase.is_exist(query={'visiting_id': visiting.id}, return_one=False)
            if results:
                for result in results:
                    result.reports = await PatientVisitingProcedureReportBase.is_exist(query={'procedure_id': result.id}, return_one=False, with_creator=True)

        except Exception as e:
            print(e)
            results = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=results)

    @strawberry.field(extensions=[UserAuthExtension(['GET_VISITING_MEDICATION'])])
    async def get_visiting_medication(self, guid: str) -> Response[PatientVisitingProcedureNode]:
        try:
            data = await PatientVisitingProcedureBase.get(guid)
        except Exception as e:
            print(e)
            data = []
        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Successfully",
            data=data)


@strawberry.type
class PatientVisitingProcedureMutation:
    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PATIENT_VISITING_PROCEDURE'])])
    async def register_visiting_patient_visiting_procedure(self, inputs: PatientVisitingProcedureInput, info: Info) -> Response[None]:
        try:
            c_input = inputs.__dict__
            # check campus
            visiting = await PatientVisitingBase.get(c_input['visiting_guid'])
            if not visiting:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Visiting does not exist",
                    data=None)
            del c_input['visiting_guid']
            c_input['visiting_id'] = visiting.id
            # check medical supply
            supply = await MedicalSupplyBase.get(c_input['medical_supply_guid'])
            if not supply:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"Medical Supply does not exist",
                    data=None
                )
            del c_input['medical_supply_guid']
            c_input['medical_supply_id'] = supply.id
            invoice_item_data = []
            check_existing_inv = await PatientVisitingProcedureBase.is_exist({'visiting_id': visiting.id, 'medical_supply_id': supply.id})
            if check_existing_inv:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message=f"{supply.name} already exists in this visiting",
                    data=None
                )
            # Check lab test insurance
            insurance = await InsuranceMedicalSupplyBase.is_exist(
                {'insurance_id': visiting.insurance.id, 'medical_supply_id': supply.id})
            insurance_coverage = insurance.price if insurance else 0
            discount = 0
            price = supply.fee
            if insurance_coverage > price:
                insurance_coverage = price
                discount = 0
            else:
                if insurance_coverage != 0:
                    discount = price - insurance_coverage
            remark = c_input['notes']
            del c_input['notes']
            save_procedure = await PatientVisitingProcedureBase.save_records([PatientVisitingProcedureIn(**c_input)], info)
            report = [PatientVisitingProcedureReportIn(**{
                'remark': remark,
                'procedure_id': save_procedure.id,
            })]
            await PatientVisitingProcedureReportBase.save_records(report, info)
            invoice_item_data.append({
                'name': supply.name,
                'quantity': 1,
                'price': price,
                'total': price,
                'guid': save_procedure.guid,
                'discount': discount,
                'insurance_coverage': insurance_coverage,
            })
            # Generate Invoice and Claims
            discount = 0
            insurance_coverage = 0
            total_bill = 0
            for item in invoice_item_data:
                total_bill += item['total']
                discount += item['discount']
                insurance_coverage += item['insurance_coverage']
            check_balance = total_bill - (insurance_coverage + discount)
            # file_to = 'accountant' if check_balance > 0 else supply.file_to
            file_to = 'accountant' if check_balance > 0 else 'emergency'
            inv = InvoiceInput(**{
                'name': "Procedure",
                'number': await generate_serial_number('invoice'),
                'patient_visiting_id': visiting.id,
                'amount': total_bill,
                'insurance_coverage': insurance_coverage,
                'discount': discount,
                # 'file_to': supply.file_to,
                'file_to': 'emergency',
            })
            save_inv = await InvoiceBase.save_records([inv], info)
            if save_inv:
                inv_items = []
                for item in invoice_item_data:
                    inv_items.append(InvoiceItemInput(**{
                        'invoice_id': save_inv.id,
                        'name': item['name'],
                        'reference': item['guid'],
                        'quantity': item['quantity'],
                        'price': item['price'],
                        'discount': item['discount'],
                        'total_amount': item['quantity'] * item['price'],
                    }))
                await InvoiceItemBase.save_records(inv_items, info)
                if insurance_coverage > 0:
                    claim_data = InsuranceClaimInput(**{
                        'amount': insurance_coverage,
                        'invoice_id': save_inv.id,
                    })
                    await InsuranceClaimBase.save_records([claim_data], info)
                file_mov_data = PatientFileMovementIn(**{
                    'campus_reference': info.context.user.campus,
                    'file_from': 'OPD Doctor',
                    'card_number': visiting.patient.card_number,
                    'reference': save_inv.guid,
                    'file_to': file_to,
                    'visiting_id': visiting.id,
                })
                await PatientFileMovementBase.save_records([file_mov_data], info)
            if file_to != 'accountant':
                file_to = 'Procedure Office'
            file_to = file_to.upper().replace('-', '')
            await WorkingPerformanceBase.register_working_performance(visiting.id, info)
            return Response(status=True, code=ResponseCode.SUCCESS,
                            message=f"Medical Support record is sent to {file_to}, Please request medication and support material from pharmacy", data=None)
        except Exception as e:
            print(e)
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message=str(e),
                            data=None)

    @strawberry.field(extensions=[UserAuthExtension(['REGISTER_PROCEDURE_REPORT'])])
    async def register_procedure_report(self, inputs: PatientVisitingProcedureReportInput, info: Info) -> Response[None]:
        try:
            procedure = await PatientVisitingProcedureBase.get(inputs.procedure_guid)
            if not procedure:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Procedure not found",
                    data=None)
            c_input = inputs.__dict__
            del c_input['procedure_guid']
            c_input['procedure_id'] = procedure.id
            report = [PatientVisitingProcedureReportIn(**c_input)]
            await PatientVisitingProcedureReportBase.save_records(report, info)
            await WorkingPerformanceBase.register_working_performance(procedure.visiting_id, info)
        except Exception as e:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message=str(e),
                data=None)

        return Response(
            status=True,
            code=ResponseCode.SUCCESS,
            message="Procedure Saved Successfully",
            data=None)
