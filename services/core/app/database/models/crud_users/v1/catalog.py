"""
📋 Catálogo declarativo de recursos, permisos y roles iniciales (crud_users v1).
"""

from enum import StrEnum
from .models import ActionEnum

class ResourceEnum(StrEnum):
    """Recursos protegidos por el sistema RBAC."""

    USERS = "users"
    ROLES = "roles"
    PERMISSIONS = "permissions"

# Matriz de acciones permitidas por recurso (por defecto todas las CRUD)
RESOURCE_PERMISSIONS_MATRIX: dict[ResourceEnum, tuple[ActionEnum, ...]] = {
    ResourceEnum.USERS: (
        ActionEnum.CREATE,
        ActionEnum.READ,
        ActionEnum.UPDATE,
        ActionEnum.DELETE,
    ),
    ResourceEnum.ROLES: (
        ActionEnum.CREATE,
        ActionEnum.READ,
        ActionEnum.UPDATE,
        ActionEnum.DELETE,
    ),
    ResourceEnum.PERMISSIONS: (
        ActionEnum.READ,  # Ej. Los permisos son catálogo fijo, solo se leen
    ),
}