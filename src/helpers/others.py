"""
Shared/cross-domain utility helpers. Domain-specific helpers (password
hashing, clinical calculations, ...) get added here incrementally as each
former service is merged in.
"""
import base64
import dataclasses
import io
import re
import secrets
import string
import zipfile
from datetime import date, datetime, timedelta
from typing import Any

import pytz
import requests
from jinja2 import Environment, FileSystemLoader
from openpyxl import load_workbook
from passlib.context import CryptContext

from src.helpers.response import Response, ResponseCode

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DAR_ES_SALAAM_TZ = pytz.timezone('Africa/Dar_es_Salaam')


def tz_now() -> datetime:
    """Current time in Africa/Dar_es_Salaam.

    NOTE: call this at the point of use. The original code (in each of the
    3 services) computed this once as a module-level constant at import
    time, so e.g. every backup filename or timestamped record got the
    process-start time instead of the actual current time.
    """
    return datetime.now(DAR_ES_SALAAM_TZ)


def data_class_from_dict(klass, d):
    try:
        field_types = {f.name: f.type for f in dataclasses.fields(klass)}
        return klass(**{f: data_class_from_dict(field_types[f], d[f]) for f in d})
    except Exception:
        return d  # Not a dataclass field


def parse_date(date_str):
    """Convert a date string to a datetime.date object."""
    return datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None


def get_hashed_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, hashed_pass: str) -> bool:
    return password_context.verify(password, hashed_pass)


def generate_random_password(length: int = 6):
    alphabet = string.ascii_letters + string.digits + "#@&"
    password = ''.join(secrets.choice(alphabet) for _ in range(length))
    return {
        "password": password,
        "hashed_password": get_hashed_password(password)
    }


def is_valid_username(username):
    """Validate username format to prevent LDAP injection."""
    return re.match(r'^[a-zA-Z0-9._-]+$', username) is not None


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def decode_base64(data):
    base64_data = re.sub(r"^data\:.+base64\,(.+)$", r"\1", data)
    try:
        return base64.b64decode(base64_data)
    except TypeError:
        return Response(status=False, code=ResponseCode.BAD_REQUEST, data='',
                        message="Please upload invalid file.")


def generate_reset_token(length=300):
    """Generate a secure token for password reset."""
    return secrets.token_urlsafe(length)


# --- Hospital-ops domain (formerly mhcs) ---

def is_zero(val):
    return int(val) == 0


def is_excel_file(decoded_file):
    if decoded_file[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':  # old XLS (binary)
        return True
    if decoded_file[:4] == b'PK\x03\x04':  # XLSX (zip-based)
        with io.BytesIO(decoded_file) as f:
            if zipfile.is_zipfile(f):
                return True
    return False


def format_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").strftime("%b %d, %Y")


def format_datetime_to_date(dt: datetime) -> str:
    return dt.strftime("%b %d, %Y") if dt else None


def datetime_now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_days_end_date_from_today(days: int) -> str:
    return (datetime.today() + timedelta(days=days)).strftime("%Y-%m-%d")


def get_previous_date_by_days(days: int) -> str:
    return (datetime.today() - timedelta(days=days)).strftime("%Y-%m-%d")


def file_headers():
    return {"Content-Type": "application/json"}


def format_currency(value):
    return f"{value:,.2f}"


def convert_image_to_base64(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def get_jinja() -> Environment:
    """Configured Jinja2 environment for the hospital-ops report templates."""
    env = Environment(loader=FileSystemLoader('src/templates'), trim_blocks=True, lstrip_blocks=True)
    env.filters['tz_logo_path'] = convert_image_to_base64
    env.filters['format_currency'] = format_currency
    return env


def to_dict(instance: Any):
    """
    Convert an object instance (e.g. SQLAlchemy model) to a dict, including
    relationships, by recursively converting them. Accepts a single instance
    or a list.
    """
    if instance is None:
        return {}
    if isinstance(instance, list):
        return [to_dict(item) for item in instance]
    if hasattr(instance, "__dict__"):
        result = {}
        for key, value in instance.__dict__.items():
            if key.startswith("_"):
                continue
            if isinstance(value, list):
                result[key] = [to_dict(item) for item in value]
            elif hasattr(value, "__dict__"):
                result[key] = to_dict(value)
            else:
                result[key] = value
        return result
    return instance


def calculate_bmi(weight, height_cm):
    height_m = height_cm / 100
    if height_m <= 0:
        raise ValueError("Height must be greater than zero.")
    if weight <= 0:
        raise ValueError("Weight must be greater than zero.")

    bmi = round(weight / (height_m ** 2), 2)
    if bmi < 18.5:
        evaluation = "Underweight"
    elif 18.5 <= bmi < 24.9:
        evaluation = "Normal weight"
    elif 25 <= bmi < 29.9:
        evaluation = "Overweight"
    else:
        evaluation = "Obesity"

    return f"{bmi} ({evaluation})"


def url_to_base64(url):
    response = requests.get(url)
    response.raise_for_status()
    return base64.b64encode(response.content).decode('utf-8')


def process_base64_excel(decoded_file: Any, expected_headers: list):
    try:
        if decoded_file[:4] == b'\xd0\xcf\x11\xe0':  # XLS (unsupported)
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Error: XLS format is not supported. Please upload an XLSX file.", data=None)
        elif decoded_file[:4] != b'PK\x03\x04':  # not XLSX
            return Response(status=False, code=ResponseCode.BAD_REQUEST,
                            message="Error: Invalid file format. Expected an XLSX file.", data=None)

        file_stream = io.BytesIO(decoded_file)
        workbook = load_workbook(file_stream, data_only=True)
        sheet = workbook.active

        if sheet.max_row < 1:
            return Response(status=False, code=ResponseCode.BAD_REQUEST, message="Excel file is empty", data=None)

        first_row = [str(cell).strip().lower().replace(" ", "_") for cell in next(sheet.iter_rows(values_only=True))]
        expected_headers = [header.lower().replace(" ", "_") for header in expected_headers]
        missing_headers = [header for header in expected_headers if header not in first_row]

        if missing_headers:
            return Response(
                status=False, code=ResponseCode.BAD_REQUEST,
                message=f"Wrong template. Missing headers: {', '.join(missing_headers)}. "
                        f"Expected headers are: {', '.join(expected_headers)}",
                data=None
            )

        data_list = []
        for row in sheet.iter_rows(min_row=2, values_only=True):
            row_data = {first_row[i]: row[i] for i in range(len(first_row)) if i < len(row)}
            data_list.append(row_data)
        return data_list

    except Exception as e:
        return Response(status=False, code=ResponseCode.BAD_REQUEST, message=f"Error processing file: {str(e)}",
                        data=None)


def calculate_age(dob):
    if not dob:
        return ""
    if isinstance(dob, str):
        dob = datetime.fromisoformat(dob).date()
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
