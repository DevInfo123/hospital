from fastapi import APIRouter

from src.helpers.response import api_response, ResponseCode
from src.modules.roles.service import RoleBase
from src.modules.user_roles.service import UserRoleBase

router = APIRouter()


@router.post("/update-user-roles-to-redis", include_in_schema=False)
async def update_user_roles_to_redis():
    all_user_roles = await UserRoleBase.get_all_user_roles()
    if all_user_roles:
        for data in all_user_roles:
            updated_permissions = {}
            role_permissions = await RoleBase.get_permissions_for_role(data.role_id)
            role = await RoleBase.is_exist({'id': data.role_id})
            if role_permissions:
                updated_permissions[str(role.guid)] = role_permissions
                await UserRoleBase.update_user_authorities([str(data.guid)], updated_permissions)
    return api_response(code=ResponseCode.SUCCESS, message="User Published to Redis Successfully")
