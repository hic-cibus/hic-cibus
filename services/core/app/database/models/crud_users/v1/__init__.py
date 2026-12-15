"""
📦 Paquete de modelos, catálogos y seeds de `crud_users` v1.
"""

from .catalog import RESOURCE_PERMISSIONS_MATRIX, ResourceEnum
from .models import (
    ActionEnum,
    CrudUsersV1Base,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
    crud_users_registry,
    metadata,
)
from .seeds import seed_admin_user, seed_default_permissions

__all__ = [
    "ActionEnum",
    "CrudUsersV1Base",
    "Permission",
    "RESOURCE_PERMISSIONS_MATRIX",
    "ResourceEnum",
    "Role",
    "RolePermission",
    "User",
    "UserRole",
    "crud_users_registry",
    "metadata",
    "seed_admin_user",
    "seed_default_permissions",
]