from typing import List

from sqlalchemy import select

from src.helpers.strawberry_input import PermissionInput, AssignPermissionToRoleInput
from src.models import PermissionModel
from src.modules import ModuleBase
from src.setup.database import async_session_scope


class PermissionService(ModuleBase[PermissionModel, PermissionInput, PermissionInput]):
    async def receive_permissions(self, permissions: List[dict], service: str):
        """
        Register a service's permission catalog and grant it to SUPER_ADMIN.

        Formerly the consumer side of the `permission-key` RabbitMQ fanout
        (all 3 services published their own permission list at startup;
        only muas consumed it). Now called directly once per domain during
        app startup - see main.py's bootstrap_permissions().
        """
        from src.modules.role_permissions.service import RolePermissionBase
        from src.modules.roles.service import RoleBase

        if len(permissions) > 0:
            for input in permissions:
                input['code'] = input['name'].replace(" ", "_").upper()
                input['service'] = service
                input1 = PermissionInput(**input)
                permission_obj = await PermissionBase.is_exist({'code': input1.code})
                if not permission_obj:
                    await PermissionBase.save_records([input1])
            # Assign all permissions to Super Admin
            role = await RoleBase.is_exist({'code': 'SUPER_ADMIN'})
            if role:
                permission_guids = await self.get_permission_guids()
                await RolePermissionBase.assign_permission_to_role(
                    AssignPermissionToRoleInput(role_guid=role.guid,
                                                permission_guids=[str(_permission) for _permission in
                                                                  permission_guids]))

    @staticmethod
    async def get_permission_guids() -> List[str]:
        """Get list of all permission uids"""
        async with async_session_scope() as session:
            stmt = select(PermissionModel.guid)
            result = await session.execute(stmt)
            return result.scalars().all()


PermissionBase = PermissionService(PermissionModel)
