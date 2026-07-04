import base64
import pdfkit
import strawberry

from src.helpers.others import file_headers, get_jinja, to_dict
from src.helpers.response import Response, ResponseCode, ExportFile
from src.helpers.strawberry_input import PaginationInput
from src.helpers.strawberry_types import PaginationNode
from src.modules.invoices.services import InvoiceBase
from src.modules.invoices.type import InvoiceNode
from src.modules.patient_visitings.services import PatientVisitingBase
from src.setup.security import Info, UserAuthExtension


@strawberry.type
class InsuranceClaimQuery:
    pass