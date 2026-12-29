"""
🌱 Funciones de inicialización de datos (Seeds) para `crud_users` v1.

Trabajan sobre una sesión abierta y NO hacen commit: quien las llama
(`seed_crud_users_db`) las ejecuta dentro de una única transacción.
Así, o se crea todo, o no se crea nada (sin estados a medias).

Cada función consulta lo que ya existe en bloque (una consulta por tabla)
y solo inserta lo que falta: son idempotentes.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
# 🧩 Terceros
from sqlalchemy.ext.asyncio import AsyncSession
# select de SQLModel (no el de SQLAlchemy): sus tipos aceptan los campos
# del modelo (Role.code, Permission.id…) y comparaciones en where()
from sqlmodel import SQLModel, select

# 🏠 Locales
from app.core.config import settings
from app.core.security import get_password_hash

from .catalog import RESOURCE_PERMISSIONS_MATRIX, ResourceEnum
from .models import (
    ActionEnum,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)

# Registro de lo creado: (tabla, resumen) para mostrarlo en consola
SeedLog = list[tuple[str, str]]


def _table(model: type[SQLModel]) -> str:
    """Nombre de la tabla del modelo (SQLModel lo tipa como declared_attr)."""
    return str(model.__tablename__)


# ─────────────────────────────────────────────────────────────────────────────
# 🛡️ Siembra de catálogo de permisos
# ─────────────────────────────────────────────────────────────────────────────
async def seed_default_permissions(
    session: AsyncSession,
    matrix: dict[ResourceEnum, tuple[ActionEnum, ...]] = RESOURCE_PERMISSIONS_MATRIX,
) -> SeedLog:
    """Crea los permisos de `matrix` que aún no existen (código `recurso:acción`)."""
    existing_codes = set(await session.scalars(select(Permission.code)))

    new_permissions = [
        Permission(resource=resource.value, action=action, code=code)
        for resource, actions in matrix.items()
        for action in actions
        if (code := f"{resource.value}:{action.value.lower()}") not in existing_codes
    ]
    if not new_permissions:
        return []

    session.add_all(new_permissions)
    await session.flush()  # asigna los id sin cerrar la transacción

    return [
        (_table(Permission), f"id: {p.id}, code: {p.code}")
        for p in new_permissions
    ]


# ─────────────────────────────────────────────────────────────────────────────
# 👤 Siembra de rol y usuario administrador
# ─────────────────────────────────────────────────────────────────────────────
async def seed_admin_user(session: AsyncSession) -> SeedLog:
    """
    Asegura el rol administrador con todos los permisos, el usuario
    administrador por defecto y el vínculo entre ambos.
    """
    log: SeedLog = []

    # 1. Rol predeterminado (ej. ADMIN)
    role = await session.scalar(
        select(Role).where(Role.code == settings.CRUD_USER_ROLE_CODE)
    )
    if role is None:
        role = Role(
            code=settings.CRUD_USER_ROLE_CODE,
            name=settings.CRUD_USER_ROLE_NAME,
            description=settings.CRUD_USER_ROLE_DESCRIPTION,
        )
        session.add(role)
        await session.flush()
        log.append((_table(Role), f"id: {role.id}, code: {role.code}"))

    # Tras el flush la BD ya asignó el id: esto lo deja claro al analizador
    assert role.id is not None

    # 2. Todos los permisos enlazados al rol (solo los que faltan)
    linked_ids = set(
        await session.scalars(
            select(RolePermission.permission_id).where(
                RolePermission.role_id == role.id
            )
        )
    )
    for permission in await session.scalars(select(Permission)):
        assert permission.id is not None  # leído de la BD: siempre tiene id
        if permission.id not in linked_ids:
            session.add(RolePermission(role_id=role.id, permission_id=permission.id))
            log.append(
                (
                    _table(RolePermission),
                    f"role_id: {role.id}, permission: {permission.code}",
                )
            )

    # 3. Usuario administrador
    user = await session.scalar(
        select(User).where(User.username == settings.CRUD_USER_USERNAME)
    )
    if user is None:
        user = User(
            username=settings.CRUD_USER_USERNAME,
            email=settings.CRUD_USER_EMAIL,
            phone=settings.CRUD_USER_PHONE,
            password_hash=get_password_hash(
                settings.CRUD_USER_PASSWORD.get_secret_value()
            ),
        )
        session.add(user)
        await session.flush()
        log.append((_table(User), f"id: {user.id}, username: {user.username}"))

    # 4. Vínculo usuario ↔ rol
    user_role = await session.get(UserRole, (user.id, role.id))
    if user_role is None:
        session.add(UserRole(user_id=user.id, role_id=role.id))
        log.append(
            (_table(UserRole), f"user_id: {user.id}, role_id: {role.id}")
        )

    return log
