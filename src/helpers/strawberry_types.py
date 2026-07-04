"""
Shared/cross-domain Strawberry GraphQL types.

Domain-specific node types (UserNode, PatientNode, WorkflowsNode, ...) live
alongside the modules that own them and get added here incrementally as each
former service is merged in. Only the truly generic, cross-cutting types
(pagination wrapper, auth error shape) belong here from the start.
"""
from typing import Optional, List, TypeVar, Generic, Union
from typing_extensions import Annotated

import strawberry

from src.modules.colleges.types import DepartmentNode

SchemaNodeType = TypeVar("SchemaNodeType")


@strawberry.type(description="Paginated Node")
class PaginationNode(Generic[SchemaNodeType]):
    items: List[SchemaNodeType]
    total_count: int


@strawberry.type
class LoginError:
    code: int
    status: bool
    message: Optional[str] = None


@strawberry.type
class CreatedBy:
    """Attached to any record's `creator`/`updater` field, resolved via a
    direct call into the identity/HR domain (src.modules.users.services.UserBase)
    instead of the old get-created-by-key RabbitMQ RPC."""
    guid: str
    first_name: str
    middle_name: Optional[str] = ""
    last_name: str


@strawberry.type(description="Approval Status Node")
class StatusNode:
    guid: str
    name: str
    button_color: Optional[str] = ""
    description: Optional[str] = None


# --- Identity/HR domain (formerly muas) ---

@strawberry.type(description="Country Node")
class CountryNode:
    guid: str
    name: str
    code: str


@strawberry.type(description="Campus Node")
class CampusNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None


@strawberry.type(description="College Node")
class CollegeNode:
    guid: str
    name: str
    code: str
    campus: CampusNode
    description: Optional[str] = None


@strawberry.type(description="Marital Status Node")
class MaritalStatusNode:
    guid: str
    name: str


@strawberry.type(description="Salutation Node")
class SalutationNode:
    guid: str
    name: str


@strawberry.type(description="User")
class UserNode:
    guid: str
    first_name: str
    last_name: str
    email: str
    username: str
    gender: str
    phone_number: str
    is_active: bool
    is_verified: bool
    user_type: str
    middle_name: Optional[str] = None
    photo: Optional[str] = None
    date_of_birth: Optional[str] = None
    postal_address: Optional[str] = None
    place_of_birth: Optional[str] = None
    physical_address: Optional[str] = None
    country: Optional[CountryNode] = None
    nin: Optional[str] = None
    staff: Optional["StaffNode"] = None
    salutation: Optional["SalutationNode"] = None
    marital_status: Optional["MaritalStatusNode"] = None


@strawberry.type(description="User Login Data")
class LoginData:
    guid: str
    first_name: str
    middle_name: Optional[str] = None
    last_name: str
    email: str
    username: str
    gender: str
    phone_number: Optional[str] = None
    is_verified: bool
    user_type: str
    salutation: Optional[str] = None
    last_login: Optional[str] = None
    photo: Optional[str] = None
    campus: Optional[str] = None


@strawberry.type
class LoginSuccess:
    code: int
    status: bool
    access_token: str
    refresh_token: str
    token_type: str
    data: LoginData


@strawberry.type(description="User Token")
class TokenNode:
    access_token: str
    refresh_token: str
    token_type: str


LoginResult = Annotated[Union[LoginSuccess, LoginError], strawberry.union("LoginResult")]


@strawberry.type(description="Permission")
class PermissionNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None
    service: Optional[str] = None


@strawberry.type(description="Paginated Permission")
class PaginatedPermission:
    items: List[PermissionNode]
    total_count: int


@strawberry.type(description="Role Node")
class RoleNode:
    guid: str
    name: str
    code: str
    description: Optional[str] = None
    service: Optional[str] = None


@strawberry.type(description="Staff Term Node")
class StaffTermNode:
    guid: str
    name: str
    description: str


@strawberry.type(description="Staff Category Node")
class StaffCategoryNode:
    guid: str
    name: str
    description: str


@strawberry.type(description="Staff")
class StaffNode:
    guid: str
    pfa_number: str
    check_number: str
    department: Optional[DepartmentNode] = None
    user: Optional[UserNode] = None
    staff_term: Optional[StaffTermNode] = None
    staff_category: Optional[StaffCategoryNode] = None
    date_employed: Optional[str] = None


@strawberry.type(description="User Access Token")
class AccessTokenNode:
    access_token: Optional[str] = None


@strawberry.type(description="Role Permission Node")
class RolePermissionNode:
    guid: str
    role: RoleNode
    permission: PermissionNode


@strawberry.type(description="User Role Node")
class UserRoleNode:
    guid: str
    role: RoleNode


# --- Hospital-ops domain (formerly mhcs) ---

@strawberry.type(description="Measure Unit Node")
class MeasureUnitNode:
    guid: Optional[str] = None
    name: str
    code: str
