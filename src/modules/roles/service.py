from typing import List

from sqlalchemy import select

from src.helpers.strawberry_input import RoleInput
from src.models import RoleModel, RolePermissionModel
from src.modules import ModuleBase
from src.setup.database import async_session_scope


class RoleService(ModuleBase[RoleModel, RoleInput, RoleInput]):
    @staticmethod
    async def get_permissions_for_role(role_id: int, guids: bool = False) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(RolePermissionModel).filter(
                RolePermissionModel.role_id == role_id,
                RolePermissionModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            role_permissions = result.scalars().all()
            if not role_permissions:
                return []
            if not guids:
                permission_codes = [role_permission.permission.code for role_permission in role_permissions]
            else:
                permission_codes = [role_permission.permission.guid for role_permission in role_permissions]
            return permission_codes


RoleBase = RoleService(RoleModel)
