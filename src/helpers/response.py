import strawberry
from typing import Generic, TypeVar, List, Optional

from starlette.responses import JSONResponse

T = TypeVar("T")


@strawberry.type
class Response(Generic[T]):
    status: bool
    code: int
    message: str
    data: Optional[T]


@strawberry.type
class ResponseType:
    status: bool
    code: int
    message: str
    data: Optional[object]


@strawberry.type
class OtherResponse:
    status: bool
    code: int
    message: str


class ResponseCode:
    # Success Codes
    SUCCESS = 200  # The request was successful.
    CREATED = 201  # Resource created successfully.
    ACCEPTED = 202  # Request accepted but not yet processed.

    # Client Error Codes
    FAILURE = 205
    BAD_REQUEST = 400  # General bad request.
    UNAUTHORIZED = 401  # Authentication failure or missing credentials.
    TOKEN_EXPIRED = 402
    FORBIDDEN = 403  # The server understood the request but refuses to authorize it.
    NOT_FOUND = 404  # Resource not found.
    METHOD_NOT_ALLOWED = 405  # Method not allowed for the resource.
    CONFLICT = 409  # Conflict, such as a duplicate entry.
    UNSUPPORTED_MEDIA_TYPE = 415  # Unsupported media type in the request.

    # Server Error Codes
    INTERNAL_SERVER_ERROR = 500  # General server error.
    SERVICE_UNAVAILABLE = 503  # Service is temporarily unavailable.
    GATEWAY_TIMEOUT = 504  # Server acting as a gateway is not receiving a timely response.

    # Custom Application Error Codes
    NO_RECORD_FOUND = 8002  # No record found matching the criteria.
    DUPLICATE = 8004  # Duplicate entry found in the system.
    RATE_LIMIT_EXCEEDED = 429  # Too many requests.
    PERMANENTLY_BLOCKED = 430
    MAINTENANCE_MODE = 503  # Service is under maintenance.

    @classmethod
    def message(cls, code):
        """Get the message associated with a response code."""
        messages = {
            cls.SUCCESS: "Request was successful.",
            cls.CREATED: "Resource was created successfully.",
            cls.ACCEPTED: "Request accepted, processing in progress.",
            cls.BAD_REQUEST: "Bad request, please check the data.",
            cls.UNAUTHORIZED: "Unauthorized access. Please provide valid credentials.",
            cls.FORBIDDEN: "You don't have permission to access this resource.",
            cls.NOT_FOUND: "Resource not found.",
            cls.METHOD_NOT_ALLOWED: "The HTTP method is not allowed for this resource.",
            cls.CONFLICT: "Request could not be completed due to a conflict.",
            cls.UNSUPPORTED_MEDIA_TYPE: "The media type is not supported by the server.",
            cls.INTERNAL_SERVER_ERROR: "Something went wrong, please try again.",
            cls.SERVICE_UNAVAILABLE: "The service is temporarily unavailable.",
            cls.GATEWAY_TIMEOUT: "Timeout error from a gateway server.",
            cls.NO_RECORD_FOUND: "No record found matching the criteria.",
            cls.DUPLICATE: "Duplicate entry found in the system.",
            cls.RATE_LIMIT_EXCEEDED: "Too many requests, please try again later.",
            cls.MAINTENANCE_MODE: "The service is currently under maintenance.",
        }
        return messages.get(code, "Unknown error.")

    @classmethod
    def is_success(cls, code):
        """Check if the response code indicates a success."""
        return code in {cls.SUCCESS, cls.CREATED, cls.ACCEPTED}

    @classmethod
    def is_error(cls, code):
        """Check if the response code indicates an error."""
        return code >= 400

    @classmethod
    def is_client_error(cls, code):
        """Check if the response code indicates a client-side error."""
        return 400 <= code < 500

    @classmethod
    def is_server_error(cls, code):
        """Check if the response code indicates a server-side error."""
        return 500 <= code < 600


class ResponseMessageCode:
    UNKNOWN_ERROR = "Something went wrong."


@strawberry.type
class ResponseData(Generic[T]):
    status: bool
    code: int
    message: str
    data: Optional[T]

    def __init__(self, data: Optional[T]):
        self.data = data
        self.status = bool(data)
        self.code = ResponseCode.SUCCESS if self.data else ResponseCode.NOT_FOUND
        self.message = (
            ResponseCode.message(ResponseCode.SUCCESS) if self.data else ResponseCode.message(ResponseCode.NOT_FOUND)
        )


def api_response(code, message=None, data=None) -> JSONResponse:
    return JSONResponse(
        status_code=code,
        content={"status": True if code == 200 else False, "code": code,
                 "message": message if message else ResponseCode.message(code), "data": data},
    )


@strawberry.scalar
class Base64String:
    @staticmethod
    def serialize(value):
        return value


@strawberry.type
class ExportFile:
    """Hospital-ops domain: base64-encoded PDF/Excel export payload."""
    base64_data: Optional[Base64String] = None
    file_name: Optional[str] = None
