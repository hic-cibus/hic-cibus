"""
🗄️ Modelos v1 de la base de datos `crud_users`.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
# 🐍 Librería estándar
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid7

# 🧩 Terceros
from sqlalchemy import (
    Column,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    MetaData,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import registry
from sqlmodel import Field, Relationship, SQLModel

# 🏠 Locales
from app.core.types import (
    CodeStr,
    EmailStr,
    HashedStr,
    NameStr,
    PhoneE164Str,
)


# ─────────────────────────────────────────────────────────────────────────────
# 🗄️ Metadatos aislados (crud_users v1)
# ─────────────────────────────────────────────────────────────────────────────
metadata = MetaData()
crud_users_registry = registry(metadata=metadata)


class CrudUsersV1Base(
    SQLModel,
    registry=crud_users_registry,
    metadata=metadata,
):
    """Clase base vinculada al MetaData aislado de `crud_users` v1."""

    __abstract__ = True


# ─────────────────────────────────────────────────────────────────────────────
# 🏷️ Enumeraciones
# ─────────────────────────────────────────────────────────────────────────────
class ActionEnum(StrEnum):
    """Acciones CRUD permitidas sobre un recurso."""

    CREATE = "CREATE"
    READ = "READ"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


# ─────────────────────────────────────────────────────────────────────────────
# 🔗 Tablas intermedias (N:M)
# ─────────────────────────────────────────────────────────────────────────────
class UserRole(CrudUsersV1Base, table=True):
    """Relación N:M entre usuarios y roles asignados."""

    __tablename__ = "user_roles"  # pyright: ignore[reportAssignmentType]


    # 🔑 Claves primarias compuestas (PK / FK)
    user_id: UUID = Field(
        sa_column=Column(
            PG_UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        description="Usuario al que se le asigna el rol.",
    )
    role_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("roles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        description="Rol asignado al usuario.",
    )

    # 🕒 Auditoría del vínculo
    assigned_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
        description="Fecha y hora de asignación (generada por la BD).",
    )

class RolePermission(CrudUsersV1Base, table=True):
    """Relación N:M entre roles y permisos CRUD."""

    __tablename__ = "role_permissions"  # pyright: ignore[reportAssignmentType]

    # 🔑 Claves primarias compuestas (PK / FK)
    role_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("roles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        description="Rol que recibe el permiso.",
    )
    permission_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("permissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        description="Permiso asignado al rol.",
    )

    # 🕒 Auditoría del vínculo
    assigned_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
        description="Fecha y hora de asignación (generada por la BD).",
    )


# ─────────────────────────────────────────────────────────────────────────────
# 🏛️ Entidades principales
# ─────────────────────────────────────────────────────────────────────────────
class User(CrudUsersV1Base, table=True):
    """Entidad principal de usuarios del sistema."""

    __tablename__ = "users"  # pyright: ignore[reportAssignmentType]

    # 🔑 Clave primaria (UUIDv7)
    id: UUID = Field(
        default_factory=uuid7,
        sa_column=Column(
            PG_UUID(as_uuid=True),
            primary_key=True,
            server_default=text("uuidv7()"),
        ),
        description="Identificador único ordenable por tiempo (UUIDv7).",
    )

    # 👤 Credenciales y contacto
    username: str = Field(
        sa_column=Column(
            String(50),
            unique=True,
            index=True,
            nullable=False,
        ),
        description="Nombre de usuario único para acceso.",
    )
    email: EmailStr = Field(
        max_length=100,
        unique=True,
        index=True,
        description="Correo electrónico único del usuario.",
    )
    phone: PhoneE164Str = Field(
        max_length=16,
        unique=True,
        description="Teléfono en formato E.164 (ej: +573001112233).",
    )
    password_hash: HashedStr = Field(
        max_length=255,
        description="Hash de la contraseña (no vacío, máx. 255 caracteres).",
    )
    is_active: bool = Field(
        default=True,
        description="Indica si la cuenta está habilitada.",
    )

    # 🕒 Auditoría y ciclo de vida
    last_login_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
        description="Último inicio de sesión registrado.",
    )
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
        description="Fecha de creación del registro.",
    )
    updated_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            DateTime(timezone=True),
            server_default=func.now(),
            onupdate=func.now(),
            nullable=False,
        ),
        description="Fecha de última actualización.",
    )

    # 🔗 Relaciones ORM
    roles: list["Role"] = Relationship(
        back_populates="users",
        link_model=UserRole,
    )

class Role(CrudUsersV1Base, table=True):
    """Catálogo de roles para control de acceso (RBAC)."""

    __tablename__ = "roles"  # pyright: ignore[reportAssignmentType]

    # 🔑 Clave primaria
    id: int | None = Field(default=None, primary_key=True)

    # 📋 Datos del rol
    code: CodeStr = Field(
        max_length=30,
        unique=True,
        description="Código único en mayúsculas, hasta 30 caracteres (ej: ADMIN).",
    )
    name: NameStr = Field(
        max_length=100,
        unique=True,
        description="Nombre legible del rol (ej: Administrador).",
    )
    description: str | None = Field(
        default=None,
        description="Descripción del rol y sus responsabilidades.",
    )
    is_active: bool = Field(
        default=True,
        description="Indica si el rol está activo.",
    )

    # 🔗 Relaciones ORM
    users: list[User] = Relationship(
        back_populates="roles",
        link_model=UserRole,
    )
    permissions: list["Permission"] = Relationship(
        back_populates="roles",
        link_model=RolePermission,
    )

class Permission(CrudUsersV1Base, table=True):
    """Catálogo de permisos CRUD por recurso."""

    __tablename__ = "permissions"  # pyright: ignore[reportAssignmentType]

    # 🔑 Clave primaria
    id: int | None = Field(default=None, primary_key=True)

    # 🛡️ Definición del permiso
    resource: str = Field(
        sa_column=Column(String(50), index=True, nullable=False),
        description="Recurso o módulo objetivo (ej. users, products).",
    )
    action: ActionEnum = Field(
        sa_column=Column(
            SAEnum(ActionEnum, name="crud_action_enum"),
            nullable=False,
        ),
        description="Operación CRUD permitida sobre el recurso.",
    )
    code: str = Field(
        sa_column=Column(
            String(100),
            unique=True,
            index=True,
            nullable=False,
        ),
        description="Código único del permiso (ej. products:update).",
    )

    # 🔗 Relaciones ORM
    roles: list[Role] = Relationship(
        back_populates="permissions",
        link_model=RolePermission,
    )