import asyncio
import os

from fastapi import APIRouter, UploadFile, File, Depends
from src.helpers.response import ResponseCode, api_response
from src.modules.tribes.input import TribeInput
from src.modules.tribes.services import TribeBase
from src.modules.users.services import UserBase
from src.setup.ldap import sync_user_to_ldap
from fastapi_limiter.depends import RateLimiter
from openpyxl import load_workbook

router = APIRouter()


@router.post("/post-users-to-ldap", dependencies=[Depends(RateLimiter(times=1, seconds=360))], include_in_schema=False)
async def post_users_ldap():
    users = await UserBase.is_exist({'is_active': True}, False)
    if not users:
        return api_response(code=ResponseCode.FAILURE, message="Failed to refresh Ldp Users")
    for user in users:
        asyncio.create_task(sync_user_to_ldap(str(user.guid)))
    return api_response(code=ResponseCode.SUCCESS, message="Ldp Users refreshed Successfully")


@router.post("/upload-tribes", include_in_schema=False)
async def upload_tribes(file: UploadFile = File(...)):
    if not file.filename.endswith('.xlsx'):
        return api_response(code=ResponseCode.BAD_REQUEST, message="Only .xlsx files are allowed.")

    file_path = f"/tmp/{file.filename}"
    try:
        with open(file_path, "wb") as f:
            f.write(await file.read())

        workbook = load_workbook(file_path)
        sheet = workbook.active

        expected_headers = ["name"]
        first_row = [cell for cell in next(sheet.iter_rows(values_only=True))]
        missing_headers = [header for header in expected_headers if header not in first_row]

        if missing_headers:
            return api_response(
                code=ResponseCode.BAD_REQUEST,
                message=(
                    f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                    f"Expected headers are: {', '.join(expected_headers)}"
                )
            )

        header_index_map = {header: idx for idx, header in enumerate(first_row)}

        data = []
        added = 0
        duplicate = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):
            item = {
                "name": row[header_index_map["name"]],
            }
            check = await TribeBase.is_exist({'name': item["name"]})
            if not check:
                added += 1
                data.append(TribeInput(**item))
            else:
                duplicate += 1

        if data:
            await TribeBase.save_records(data, None)
    except Exception as e:
        print(e)
        return api_response(code=ResponseCode.BAD_REQUEST, message="Failed")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
    return api_response(code=ResponseCode.SUCCESS, message=f"{added} Added, {duplicate} Duplicated", data=None)
