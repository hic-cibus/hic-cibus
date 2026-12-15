"""
🌱 Funciones de inicialización de datos (Seeds) para `crud_users` v1.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
# 🏠 Locales
from app.core.config import settings
from app.core.security import get_password_hash
from app.database.crud import CRUDManager

from .catalog import RESOURCE_PERMISSIONS_MATRIX, ResourceEnum
from .models import (
    ActionEnum,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)


# ─────────────────────────────────────────────────────────────────────────────
# 🛡️ Siembra de catálogo de permisos
# ─────────────────────────────────────────────────────────────────────────────
async def seed_default_permissions(
    crud: CRUDManager,
    matrix: dict[ResourceEnum, tuple[ActionEnum, ...]] = RESOURCE_PERMISSIONS_MATRIX,
) -> list[tuple[str, str]]:
    """
    Crea el catálogo base de permisos definidos en `matrix` si aún no existen.

    Returns:
        Lista de tuplas `(tabla, resumen)` de los registros recién insertados.
    """
    created_records: list[tuple[str, str]] = []

    for resource, actions in matrix.items():
        for action in actions:
            perm_code = f"{resource.value}:{action.value.lower()}"

            permission = await crud.get(
                Permission,
                {"code": perm_code},
                single_result=True,
            )
            if not permission:
                permission = await crud.add(
                    Permission(
                        resource=resource.value,
                        action=action,
                        code=perm_code,
                    )
                )
                created_records.append(
                    (
                        Permission.__tablename__,
                        f"id: {permission.id}, code: {permission.code}",
                    )
                )

    return created_records


# ─────────────────────────────────────────────────────────────────────────────
# 👤 Siembra de rol y usuario administrador
# ─────────────────────────────────────────────────────────────────────────────
async def seed_admin_user(crud: CRUDManager) -> list[tuple[str, str]]:
    """
    Crea el rol administrador, le asigna todos los permisos existentes,
    crea el usuario administrador por defecto y establece su vínculo N:M.

    Returns:
        Lista de tuplas `(tabla, resumen)` de los registros recién insertados.
    """
    created_records: list[tuple[str, str]] = []

    # 1. Buscar o crear el rol predeterminado (ej. ADMIN)
    role = await crud.get(
        Role,
        {"code": settings.CRUD_USER_ROLE_CODE},
        single_result=True,
    )
    if not role:
        role = await crud.add(
            Role(
                code=settings.CRUD_USER_ROLE_CODE,
                name=settings.CRUD_USER_ROLE_NAME,
                description=settings.CRUD_USER_ROLE_DESCRIPTION,
            )
        )
        created_records.append(
            (
                Role.__tablename__,
                f"id: {role.id}, code: {role.code}",
            )
        )

    assert role.id is not None

    # 2. Enlazar todos los permisos existentes en BD al rol administrador
    all_permissions = await crud.get(Permission)
    for permission in all_permissions:
        assert permission.id is not None
        role_perm = await crud.get(
            RolePermission,
            {"role_id": role.id, "permission_id": permission.id},
            single_result=True,
        )
        if not role_perm:
            await crud.add(
                RolePermission(
                    role_id=role.id,
                    permission_id=permission.id,
                )
            )
            created_records.append(
                (
                    RolePermission.__tablename__,
                    f"role_id: {role.id}, permission: {permission.code}",
                )
            )

    # 3. Verificar o crear el usuario administrador
    user = await crud.get(
        User,
        {"username": settings.CRUD_USER_USERNAME},
        single_result=True,
    )
    if not user:
        raw_password = settings.CRUD_USER_PASSWORD.get_secret_value()

        user = await crud.add(
            User(
                username=settings.CRUD_USER_USERNAME,
                email=settings.CRUD_USER_EMAIL,
                phone=settings.CRUD_USER_PHONE,
                password_hash=get_password_hash(raw_password),
            )
        )
        created_records.append(
            (
                User.__tablename__,
                f"id: {user.id}, username: {user.username}",
            )
        )

    # 4. Asegurar el vínculo N:M en la tabla intermedia UserRole
    user_role = await crud.get(
        UserRole,
        {"user_id": user.id, "role_id": role.id},
        single_result=True,
    )
    if not user_role:
        await crud.add(
            UserRole(
                user_id=user.id,
                role_id=role.id,
            )
        )
        created_records.append(
            (
                UserRole.__tablename__,
                f"user_id: {user.id}, role_id: {role.id}",
            )
        )

    return created_records