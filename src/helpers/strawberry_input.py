from datetime import date
from typing import Optional, List
from uuid import UUID

import strawberry

from src.helpers.strawberry_types import PaginationNode  # re-exported for modules that import it from here


def validate_fields(obj, *fields):
    """Helper function to validate the required fields in any input object."""
    missing_fields = [
        field for field in fields
        if getattr(obj, field) is None or
           (isinstance(getattr(obj, field), str) and not getattr(obj, field).strip())
    ]
    if missing_fields:
        raise ValueError(f"The following fields cannot be empty or whitespace-only: {', '.join(missing_fields)}")


@strawberry.input
class Filter:
    key: Optional[str] = None
    value: Optional[str] = None


@strawberry.input
class Content:
    key: Optional[str] = None
    value: Optional[str] = None


@strawberry.input
class PaginationInput:
    offset: int = 0
    limit: int = 10
    search: Optional[str] = None
    filter: Optional[Filter] = None
    content: Optional[Content] = None  # extra ad-hoc filter, hospital-ops domain


@strawberry.input()
class ForwardStatusInput:
    """Submit/approve action against a chain-of-approval record."""
    guid: str
    status: str
    reason: Optional[str] = None


@strawberry.input()
class ReportInput:
    start_date: str
    end_date: str
    my_report: Optional[bool] = False
    campus: Optional[str] = None
    filter: Optional[Filter] = None
    guid: Optional[str] = None


@strawberry.input(description="Measure Unit Input")
class MeasureUnitInput:
    guid: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None


@strawberry.input(description="Patient Input")
class PatientInput:
    guid: Optional[str] = None
    first_name: str
    middle_name: Optional[str] = None
    last_name: str
    email: str
    gender: str
    date_of_birth: date
    place_of_birth: Optional[str] = None
    nin: Optional[str] = None

    def validate(self):
        validate_fields(self, 'first_name', 'last_name', 'gender')


@strawberry.input(description="Approval Status Input")
class StatusInput:
    guid: Optional[str] = None
    name: str
    button_color: str
    description: str

    def validate(self):
        validate_fields(self, 'name')


@strawberry.input(description="Workflow Input")
class WorkflowsInput:
    guid: str
    name: str
    code: str
    description: str


@strawberry.input(description="Chain Of Approval Input")
class ChainOfApprovalInput:
    guid: str
    previous_status: str
    new_status: str


# --- Identity/HR domain (formerly muas) ---

@strawberry.input(description="User Input")
class UserInput:
    guid: Optional[str] = None
    first_name: str
    middle_name: Optional[str] = None
    last_name: str
    email: str
    gender: str
    phone_number: str
    country_guid: str
    date_of_birth: str
    marital_status_guid: str
    nin: Optional[str] = None
    physical_address: Optional[str] = None
    place_of_birth: str
    postal_address: Optional[str] = None
    salutation_guid: str
    user_type: str

    def validate(self):
        validate_fields(self, 'first_name', 'last_name', 'gender', 'email', 'phone_number', 'marital_status_guid',
                        'salutation_guid')


@strawberry.input
class FullUserInput:
    guid: Optional[str] = None
    first_name: str
    middle_name: Optional[str]
    username: str
    user_type: str
    password: str
    last_name: str
    email: str
    gender: str
    phone_number: str
    country_id: int
    date_of_birth: str
    marital_status_id: int
    salutation_id: int
    nin: Optional[str]
    physical_address: Optional[str]
    postal_address: Optional[str]
    place_of_birth: str

    def validate(self):
        validate_fields(self, 'user_type', 'first_name', 'last_name', 'gender', 'phone_number', 'password')


@strawberry.input
class UpdateUserInput:
    guid: Optional[str] = None
    first_name: str
    middle_name: Optional[str]
    user_type: str
    last_name: str
    email: str
    gender: str
    phone_number: str
    country_id: int
    date_of_birth: str
    marital_status_id: int
    salutation_id: int
    nin: Optional[str]
    physical_address: Optional[str]
    postal_address: Optional[str]
    place_of_birth: str

    def validate(self):
        validate_fields(self, 'user_type', 'first_name', 'last_name', 'gender', 'phone_number')


@strawberry.input(description="Permission Input")
class PermissionInput:
    guid: Optional[str] = None
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    service: Optional[str] = None

    def validate(self):
        if not self.name.strip():
            raise ValueError("The 'name' field cannot be empty or whitespace-only.")


@strawberry.input(description="Role Input")
class RoleInput:
    guid: Optional[str] = None
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    service: Optional[str] = None

    def validate(self):
        if not self.name.strip():
            raise ValueError("The 'name' field cannot be empty or whitespace-only.")


@strawberry.input(description="Country Input")
class CountryInput:
    guid: Optional[str] = None
    name: str
    code: str


@strawberry.input(description="Campus Input")
class CampusInput:
    guid: Optional[str] = None
    name: str
    code: str
    description: Optional[str]


@strawberry.input(description="College Input")
class CollegeInput:
    guid: Optional[str] = None
    name: str
    code: str
    campus_guid: str
    description: Optional[str] = None


@strawberry.input
class CollegeInsertInput:
    guid: Optional[str] = None
    name: str
    code: str
    campus_id: int
    description: Optional[str] = None


@strawberry.input(description="Staff Terms Input")
class StaffTermInput:
    guid: Optional[str] = None
    name: str
    description: str

    def validate(self):
        if not self.name.strip():
            raise ValueError("The name field cannot be empty or whitespace-only.")


@strawberry.input(description="Staff Category Input")
class StaffCategoryInput:
    guid: Optional[str] = None
    name: str
    description: str

    def validate(self):
        validate_fields(self, 'description', 'name')


@strawberry.input
class StaffInput:
    guid: Optional[str] = None
    pfa_number: str
    check_number: str
    staff_category_guid: str
    department_guid: str
    staff_term_guid: str
    date_employed: str
    expected_retire_date: Optional[str] = None

    def validate(self):
        validate_fields(self, 'pfa_number', 'staff_category_uid', 'staff_term_uid')


@strawberry.input
class StaffRegisterInput:
    user: UserInput
    staff: StaffInput


@strawberry.input
class FullStaffInput:
    guid: Optional[str] = None
    user_id: int
    pfa_number: str
    check_number: str
    staff_category_id: int
    staff_term_id: int
    department_id: int
    date_employed: str
    expected_retire_date: Optional[str] = None

    def validate(self):
        validate_fields(self, 'pfa_number', 'check_number', 'date_employed')


@strawberry.input()
class RolePermissionInput:
    guid: Optional[str] = None
    role_id: int
    permission_id: int

    def validate(self):
        validate_fields(self, 'role_id', 'permission_id')


@strawberry.input(description="Assign Permission To Role Input")
class AssignPermissionToRoleInput:
    guid: Optional[str] = None
    role_guid: UUID
    permission_guids: List[UUID]


@strawberry.input()
class UserRoleInput:
    guid: Optional[str] = None
    role_id: int
    user_id: int

    def validate(self):
        validate_fields(self, 'role_id', 'user_id')


@strawberry.input(description="Assign Role To User Input")
class AssignRoleToUserInput:
    guid: Optional[str] = None
    user_guid: UUID
    role_guids: List[UUID]


@strawberry.input(description="User Password Change Input")
class ChangePasswordInput:
    old_password: str
    new_password: str


@strawberry.input(description="Recover Password Input")
class RecoverPasswordInput:
    password: str
    token: str
    guid: str


@strawberry.input
class PasswordUserInput:
    guid: UUID
    password: str

    def validate(self):
        validate_fields(self, 'password')


@strawberry.input
class UpdateMyProfile:
    guid: str
    photo: Optional[str] = None
    email: str
    phone_number: str
    nin: Optional[str] = None
    physical_address: Optional[str] = None
    place_of_birth: Optional[str] = None

    def validate(self):
        validate_fields(self, 'email', 'guid')


@strawberry.input(description="Marital Status Input")
class MaritalStatusInput:
    guid: Optional[str] = None
    name: str

    def validate(self):
        validate_fields(self, 'name')


@strawberry.input(description="Salutation Input")
class SalutationInput:
    guid: Optional[str] = None
    name: str

    def validate(self):
        validate_fields(self, 'name')
