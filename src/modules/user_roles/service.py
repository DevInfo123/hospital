from typing import List, Dict, Optional

from sqlalchemy import select

from src.helpers.strawberry_input import RolePermissionInput
from src.models import UserRoleModel, UserModel
from src.modules import ModuleBase
from src.setup.database import async_session_scope
from src.setup.redis import get_redis


class UserRoleService(ModuleBase[UserRoleModel, RolePermissionInput, RolePermissionInput]):
    @staticmethod
    async def get_all_users_assigned_to_the_role(role_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = (
                select(UserModel.guid)
                .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
                .filter(UserRoleModel.role_id == role_id, UserRoleModel.is_deleted.is_(False))
            )
            result = await session.execute(stmt)
            data = result.scalars().all()
            return list(data)

    @staticmethod
    async def get_all_user_roles():
        async with async_session_scope() as session:
            stmt = (
                select(UserModel.guid, UserRoleModel.role_id)
                .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
                .filter(UserRoleModel.is_deleted.is_(False))
            )
            result = await session.execute(stmt)
            return result.fetchall()

    @staticmethod
    async def get_role_guids_assigned_to_user(user_id: int) -> List[str]:
        async with async_session_scope() as session:
            stmt = select(UserRoleModel).filter(
                UserRoleModel.user_id == user_id,
                UserRoleModel.is_deleted.is_(False))
            result = await session.execute(stmt)
            user_roles = result.scalars().all()
            guids = []
            if user_roles:
                guids = [user_role.role.guid for user_role in user_roles]

            return guids

    @staticmethod
    async def receive_update_redis_user_authorities_message(body: Dict):
        """Apply a role/permission change to the Redis authority cache for one or more users."""
        if len(body) > 0:
            redis = await get_redis()
            request_type = body.get('request_type')
            user_guids = body.get('user_guids')
            for user_guid in user_guids:
                if request_type == 'add':
                    role_permissions = body.get('role_permissions')
                    await redis.save_user_roles_and_permissions(user_guid, role_permissions)
                elif request_type == 'remove':
                    role_permissions = body.get('role_permissions')
                    role_guid = role_permissions['role_guid']
                    permission_to_remove = role_permissions['permission_to_remove']
                    await redis.remove_user_authority(user_guid, role_guid, permission_to_remove)

    @staticmethod
    async def update_user_authorities(user_guids: List[str], role_permissions: Dict,
                                      request_type: str = 'add') -> None:
        """
        Push a role/permission change into the Redis authority cache.

        Formerly published to the `user-authorities-routing-key` RabbitMQ
        exchange, which muas consumed from itself purely to decouple the
        Redis write from the mutation's request/response cycle. Now a
        direct call - see receive_update_redis_user_authorities_message.
        """
        if not user_guids:
            return
        body = {"request_type": request_type, "user_guids": user_guids, "role_permissions": role_permissions}
        await UserRoleBase.receive_update_redis_user_authorities_message(body)


UserRoleBase = UserRoleService(UserRoleModel)
