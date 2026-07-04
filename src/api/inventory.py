import os, re
from enum import Enum

from openpyxl import load_workbook
from fastapi import APIRouter, UploadFile, File, Depends, Form

from src.helpers.others import to_dict
from src.helpers.response import ResponseCode, api_response
from src.modules.area_of_residences.input import AreaOfResidenceInput
from src.modules.area_of_residences.services import AreaOfResidenceBase
from src.modules.diseases.input import DiseaseInput
from src.modules.diseases.services import DiseaseBase
from src.modules.insurance_medicines.inputs import InsuranceMedicineListIn
from src.modules.insurance_medicines.services import InsuranceMedicineBase
from src.modules.insurance_tests.inputs import InsuranceTestListIn
from src.modules.insurance_tests.services import InsuranceTestBase
from src.modules.insurances.services import InsuranceBase
from src.modules.inventories.inputs import InventoryIn
from src.modules.inventories.services import InventoryBase
from src.modules.inventory_batch_list.services import InventoryBatchListBase
from src.modules.lab_tests.services import LabTestBase
from src.modules.measure_units.services import MeasureUnitBase
from src.modules.patients.services import PatientBase
from src.setup.redis import get_redis

router = APIRouter()



@router.post("/upload-inventories", include_in_schema=False)
async def upload_inventories(file: UploadFile = File(...)):
    # Validate file extension
    if not file.filename.endswith('.xlsx'):
        return api_response(code=ResponseCode.BAD_REQUEST, message="Only .xlsx files are allowed.")

    # Save the file temporarily
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    # Load and read the Excel file
    workbook = load_workbook(file_path)
    sheet = workbook.active  # Reads the first sheet by default

    # Define expected headers
    expected_headers = ["name", "type", "measure_unit", "min_quantity", "is_expired", "is_reusable", "require_material"]

    # Get the first row as headers
    first_row = [cell for cell in next(sheet.iter_rows(values_only=True))]

    # Identify missing headers
    missing_headers = [header for header in expected_headers if header not in first_row]

    # Return error if headers are missing
    if missing_headers:
        return api_response(
            code=ResponseCode.BAD_REQUEST,
            message=(
                f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                f"Expected headers are: {', '.join(expected_headers)}"
            )
        )

    # Create a mapping from header to index for easy access
    header_index_map = {header: idx for idx, header in enumerate(first_row)}

    # Extract data based on specific fields
    data = []
    added = 0
    duplicate = 0
    for row in sheet.iter_rows(min_row=2, values_only=True):  # Start from second row (skip headers)
        # Build a dictionary for each row with required fields
        measure_unit = row[header_index_map["measure_unit"]]
        unit = await MeasureUnitBase.is_exist({"name": measure_unit})
        if not unit:
            return api_response(code=ResponseCode.SUCCESS, message=f"Measure unit {measure_unit} is not defined", data=None)

        item = {
            "name": row[header_index_map["name"]],
            "type": row[header_index_map["type"]],
            "measure_unit_id": unit.id,
            "min_quantity": row[header_index_map["min_quantity"]],
            "is_expired": True if row[header_index_map["is_expired"]] == 1 else False,
            "is_reusable": True if row[header_index_map["is_reusable"]] == 1 else False,
            "require_material": True if row[header_index_map["require_material"]] == 1 else False,
        }
        check = await InventoryBase.is_exist({'name': item["name"]})
        if not check:
            added += 1
            data.append(InventoryIn(**item))
        else:
            duplicate += 1

    # Print extracted data
    if data:
        await InventoryBase.save_records(data, None)

    return api_response(code=ResponseCode.SUCCESS, message=f"{added} Added, {duplicate} Duplicated", data=data)

@router.post("/upload-diseases", include_in_schema=False)
async def upload_diseases(file: UploadFile = File(...)):
    # Validate file extension
    if not file.filename.endswith('.xlsx'):
        return api_response(code=ResponseCode.BAD_REQUEST, message="Only .xlsx files are allowed.")

    # Save the file temporarily
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    # Load and read the Excel file
    workbook = load_workbook(file_path)
    sheet = workbook.active  # Reads the first sheet by default

    # Define expected headers
    expected_headers = ["name", "short_name", "description"]

    # Get the first row as headers
    first_row = [cell for cell in next(sheet.iter_rows(values_only=True))]

    # Identify missing headers
    missing_headers = [header for header in expected_headers if header not in first_row]

    # Return error if headers are missing
    if missing_headers:
        return api_response(
            code=ResponseCode.BAD_REQUEST,
            message=(
                f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                f"Expected headers are: {', '.join(expected_headers)}"
            )
        )

    # Create a mapping from header to index for easy access
    header_index_map = {header: idx for idx, header in enumerate(first_row)}

    # Extract data based on specific fields
    data = []
    added = 0
    duplicate = 0
    for row in sheet.iter_rows(min_row=2, values_only=True):  # Start from second row (skip headers)
        # Build a dictionary for each row with required fields
        item = {
            "name": row[header_index_map["name"]],
            "short_name": row[header_index_map["short_name"]],
            "description": row[header_index_map["description"]],
        }
        check = await DiseaseBase.is_exist({'name': item["name"]})
        if not check:
            added += 1
            data.append(DiseaseInput(**item))
        else:
            duplicate += 1

    # Print extracted data
    if data:
        await DiseaseBase.save_records(data, None)

    return api_response(code=ResponseCode.SUCCESS, message=f"{added} Added, {duplicate} Duplicated", data=None)

class UploadType(str, Enum):
    medicine = "Medicine"
    lab_test = "Lab Test"

class InsuranceList(str, Enum):
    medicine = "NHIF"

@router.post("/upload-insurance-prices", include_in_schema=False)
async def upload_insurance_prices(file: UploadFile = File(...), upload_type: UploadType = Form(...), insurance: InsuranceList = Form(...)):
    # Validate file extension
    if not file.filename.endswith('.xlsx'):
        return api_response(code=ResponseCode.BAD_REQUEST, message="Only .xlsx files are allowed.")

    # Save the file temporarily
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    # Load and read the Excel file
    workbook = load_workbook(file_path)
    sheet = workbook.active  # Reads the first sheet by default

    # Define expected headers
    expected_headers = ["Code", "Name", "Price", "Next Due Day"]

    # Get the first row as headers
    first_row = [cell for cell in next(sheet.iter_rows(values_only=True))]

    # Identify missing headers
    missing_headers = [header for header in expected_headers if header not in first_row]

    # Return error if headers are missing
    if missing_headers:
        return api_response(
            code=ResponseCode.BAD_REQUEST,
            message=(
                f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                f"Expected headers are: {', '.join(expected_headers)}"
            )
        )

    ins = await InsuranceBase.is_exist({'code': insurance.value})
    if ins is None:
        return api_response(
            code=ResponseCode.BAD_REQUEST,
            message=f"Insurance with code {insurance.value} does not exist.",)
    # Create a mapping from header to index for easy access
    header_index_map = {header: idx for idx, header in enumerate(first_row)}

    # Extract data based on specific fields
    data = []
    added = 0
    duplicate = 0
    for row in sheet.iter_rows(min_row=2, values_only=True):  # Start from second row (skip headers)
        # Build a dictionary for each row with required fields
        name = row[header_index_map["Name"]]
        if upload_type.value == "Medicine":
            check = await InventoryBase.is_exist({'name': name})
            if check:
                item = {
                    "insurance_id": ins.id,
                    "price": row[header_index_map["Price"]],
                    "next_due_days": row[header_index_map["Next Due Day"]],
                    "inventory_id": check.id,
                    "code": row[header_index_map["Code"]],
                }
                check = await InsuranceMedicineBase.is_exist({'inventory_id': item["inventory_id"], 'insurance_id': item['insurance_id'] })
                if not check:
                    added += 1
                    data.append(InsuranceMedicineListIn(**item))
                else:
                    duplicate += 1
            else:
                return api_response(
                    code=ResponseCode.BAD_REQUEST,
                    message=(
                        f"Medicine {name} is not found"
                    )
                )
        elif upload_type.value == "Lab Test":
            check = await LabTestBase.is_exist({'name': name})
            if check:
                item = {
                    "insurance_id": ins.id,
                    "price": row[header_index_map["Price"]],
                    "next_due_days": row[header_index_map["Next Due Day"]],
                    "lab_test_id": check.id,
                    "code": row[header_index_map["Code"]],
                }
                check = await InsuranceTestBase.is_exist(
                    {'lab_test_id': item["lab_test_id"], 'insurance_id': item['insurance_id']})
                if not check:
                    added += 1
                    data.append(InsuranceTestListIn(**item))
                else:
                    duplicate += 1
            else:
                return api_response(
                    code=ResponseCode.BAD_REQUEST,
                    message=(
                        f"Lab Test {name} is not found"
                    )
                )
        else:
            return api_response(
                code=ResponseCode.BAD_REQUEST,
                message="Invalid upload type")
    # Print extracted data
    if data:
        if upload_type.value == "Medicine":
            await InsuranceMedicineBase.save_records(data, None)
        if upload_type.value == "Lab Test":
            await InsuranceTestBase.save_records(data, None)

    return api_response(code=ResponseCode.SUCCESS, message=f"{added} Added, {duplicate} Duplicated", data=None)

@router.post("/upload-area-of-residence", include_in_schema=False)
async def upload_area_of_residence(file: UploadFile = File(...)):
    # Validate file extension
    if not file.filename.endswith('.xlsx'):
        return api_response(code=ResponseCode.BAD_REQUEST, message="Only .xlsx files are allowed.")

    # Save the file temporarily
    file_path = f"/tmp/{file.filename}"
    try:
        with open(file_path, "wb") as f:
            f.write(await file.read())

        # Load and read the Excel file
        workbook = load_workbook(file_path)
        sheet = workbook.active  # Reads the first sheet by default

        # Define expected headers
        expected_headers = ["name", "code"]

        # Get the first row as headers
        first_row = [cell for cell in next(sheet.iter_rows(values_only=True))]

        # Identify missing headers
        missing_headers = [header for header in expected_headers if header not in first_row]

        # Return error if headers are missing
        if missing_headers:
            return api_response(
                code=ResponseCode.BAD_REQUEST,
                message=(
                    f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                    f"Expected headers are: {', '.join(expected_headers)}"
                )
            )

        # Create a mapping from header to index for easy access
        header_index_map = {header: idx for idx, header in enumerate(first_row)}

        # Extract data based on specific fields
        data = []
        added = 0
        duplicate = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):  # Start from second row (skip headers)
            # Build a dictionary for each row with required fields
            item = {
                "name": row[header_index_map["name"]],
                "code": row[header_index_map["code"]],
            }
            check = await AreaOfResidenceBase.is_exist({'name': item["name"]})
            if not check:
                added += 1
                data.append(AreaOfResidenceInput(**item))
            else:
                duplicate += 1

        # Print extracted data
        if data:
            await AreaOfResidenceBase.save_records(data, None)
    except Exception as e:
        print(e)
        return api_response(code=ResponseCode.BAD_REQUEST, message="Failed")
    finally:
        # Clean up: Delete the temporary file
        if os.path.exists(file_path):
            os.remove(file_path)
    return api_response(code=ResponseCode.SUCCESS, message=f"{added} Added, {duplicate} Duplicated", data=None)

@router.post("/update-inventory-pricing", include_in_schema=False)
async def update_inventory_pricing():
    inventories = await InventoryBase.is_exist({'is_deleted': False}, False)
    if inventories:
        for item in inventories:
            # get inventory batch price
            price = await InventoryBatchListBase.get_inventory_price(item.id)
            if price:
                print(f"{item.name} Updated: {price}")
                await InventoryBase.update(item, {'price': price }, None)
    return api_response(code=ResponseCode.SUCCESS, message=f"Price successfully.")
# @router.post("/delete_ldif_user")
# async def delete_all_user_in_ldap():
#     ldap_manager = LDAPManager()
#     # Push the LDIF file
#     ldap_manager.delete_all_users()
#     return api_response(code=ResponseCode.SUCCESS, message=f"User Deleted successfully.")

@router.post("/reset_card_number_redis", include_in_schema=False)
async def reset_card_number_redis():
    # 1. Get patient with greatest ID
    patient = await PatientBase.get_with_greatest_id()

    if not patient or not patient.card_number:
        return api_response(
            code=ResponseCode.NOT_FOUND,
            message="No valid patient card number found. Redis not updated."
        )

    # 2. Clean card number: "00-58-61" -> "005861"
    clean_card = re.sub(r"\D", "", patient.card_number)

    # 3. Increment by 1 and keep leading zeros
    next_card_number = f"{int(clean_card) + 1:06d}"

    # 4. Set in Redis ONLY (no increment, no pipeline needed)
    redis = await get_redis()
    await redis.hset("serial-numbers:CDN", "CARD", next_card_number)

    return api_response(
        code=ResponseCode.SUCCESS,
        message="Card number synced to Redis successfully."
    )
