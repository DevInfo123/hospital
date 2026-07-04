from src.helpers.strawberry_input import RolePermissionInput, AssignPermissionToRoleInput
from src.models import RolePermissionModel
from src.modules import ModuleBase
from src.modules.roles.service import RoleBase
from src.modules.user_roles.service import UserRoleBase


class RolePermissionService(ModuleBase[RolePermissionModel, RolePermissionInput, RolePermissionInput]):
    @staticmethod
    async def assign_permission_to_role(inputs: AssignPermissionToRoleInput) -> bool:
        role = await RoleBase.get(str(inputs.role_guid))
        if role is None:
            print("Role Not Found")
            return False
        permissions = inputs.permission_guids
        if len(permissions) == 0:
            print("No any permissions to assign")
            return False
        updated_permissions = {}
        new_update = []
        from src.modules.permissions.service import PermissionBase
        for permission_guid in inputs.permission_guids:
            permission = await PermissionBase.get(permission_guid)
            if permission is None:
                print(f"'{str(permission_guid)}' is not in permissions list")
                continue
            role_permission = await RolePermissionBase.is_exist({'permission_id': permission.id, 'role_id': role.id})
            if role_permission is None:
                input = RolePermissionInput(
                    permission_id=permission.id,
                    role_id=role.id
                )
                await RolePermissionBase.save_records([input])
                new_update.append(input)
        if new_update:
            role_permissions = await RoleBase.get_permissions_for_role(role.id)
            updated_permissions[str(role.guid)] = role_permissions
            all_uses_with_role = await UserRoleBase.get_all_users_assigned_to_the_role(role.id)
            await UserRoleBase.update_user_authorities(all_uses_with_role, updated_permissions)


RolePermissionBase = RolePermissionService(RolePermissionModel)
