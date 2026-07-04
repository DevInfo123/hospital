from src.models import DepartmentModel
from src.modules import ModuleBase
from src.modules.colleges.inputs import DepartmentInput


class DepartmentService(ModuleBase[DepartmentModel, DepartmentInput, DepartmentInput]):
    pass


DepartmentBase = DepartmentService(DepartmentModel)
