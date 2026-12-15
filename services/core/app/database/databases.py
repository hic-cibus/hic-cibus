"""
📂 Punto de entrada y ciclo de vida de las bases de datos del sistema.

Configura la inicialización de tablas, las dependencias de sesión y CRUD
para FastAPI, y la creación de registros iniciales (seed) con salida visual
mediante Rich.
"""

# ─────────────────
# 📦 Importaciones
# ─────────────────
# 🐍 Librería estándar
from collections.abc import AsyncGenerator, Callable
from typing import Annotated

# 🧩 Librerías de terceros
from fastapi import Depends
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy import MetaData, inspect
from sqlalchemy.engine import Connection

# ⚙️ Configuración y utilidades internas
from app.core.config import settings
from app.core.security import get_password_hash
from app.database.crud import CRUDManager
from app.utils.console import print_panel

# 🗄️ Infraestructura y modelos de base de datos
from .manager import DatabaseManager
from .registry import DATABASES, DatabaseKey
from app.database.models.crud_users import v1 as crud_users_v1


# ────────────────────────────────────────
# 🚀 Inicialización y conexión de bases de datos
# ────────────────────────────────────────
def _sync_create_missing_tables(
    sync_conn: Connection,
    metadata: MetaData,
) -> list[str]:
    """Crea las tablas faltantes y devuelve los nombres de las creadas."""
    existing_tables = set(inspect(sync_conn).get_table_names())
    expected_tables = set(metadata.tables.keys())
    created_tables = sorted(expected_tables - existing_tables)

    metadata.create_all(sync_conn)
    return created_tables


async def initialize_databases(
    databases: dict[DatabaseKey, DatabaseManager] = DATABASES,
) -> None:
    """
    Verifica la conexión con cada base de datos, crea las tablas faltantes
    si aún no existen e imprime el estado real en consola.
    """
    messages: list[tuple[str, str]] = []
    any_created = False

    for db_key, manager in databases.items():
        async with manager.engine.begin() as conn:
            created_tables = await conn.run_sync(
                _sync_create_missing_tables,
                manager.metadata,
            )

        safe_url = manager.engine.url.render_as_string(hide_password=True)

        if created_tables:
            any_created = True
            tables_list = ", ".join(created_tables)
            status = f"{safe_url} (tablas creadas: {tables_list})"
        else:
            status = f"{safe_url} (conectada, esquema verificado)"

        messages.append((db_key.value, status))

    if messages:
        title = (
            "Bases de datos inicializadas"
            if any_created
            else "Bases de datos conectadas"
        )
        print_panel(
            title=title,
            messages=messages,
            style="check arrow",
        )

async def close_databases(
    databases: dict[DatabaseKey, DatabaseManager] = DATABASES,
) -> None:
    """
    Cierra ordenadamente los pools de conexiones de todas las bases de datos
    registradas e imprime un resumen en consola.
    """
    messages: list[tuple[str, str]] = []

    for db_key, manager in databases.items():
        await manager.close()
        safe_url = manager.engine.url.render_as_string(hide_password=True)
        messages.append((db_key.value, f"{safe_url} (pool cerrado)"))

    if messages:
        print_panel(
            title="Bases de datos desconectadas",
            messages=messages,
            style="check arrow",
        )

# ───────────────────────────────────────────────────
# 🔌 Fábrica de dependencias CRUD
# ───────────────────────────────────────────────────
def make_crud_dep(
    session_dep: Callable[[], AsyncGenerator[AsyncSession, None]],
) -> Callable[[AsyncSession], CRUDManager]:
    """Genera una dependencia FastAPI que envuelve la sesión en CRUDManager."""

    def _get_crud(
        session: Annotated[AsyncSession, Depends(session_dep)],
    ) -> CRUDManager:
        return CRUDManager(session)

    return _get_crud


# ───────────────────────────────────────────────────
# 🧭 Dependencias por base de datos
# ───────────────────────────────────────────────────
# Sesiones
get_user_auth_session = DATABASES[DatabaseKey.CRUD_USERS_V1].get_session

# Gestores CRUD
get_user_crud = make_crud_dep(get_user_auth_session)

# Alias tipados para inyección directa en endpoints
UserCrudDep = Annotated[CRUDManager, Depends(get_user_crud)]


# ───────────────────────────────────────────────────
# 🌱 Datos iniciales (Seed)
# ───────────────────────────────────────────────────
async def seed_crud_users_db() -> None:
    """
    Ejecuta en orden la carga inicial de `crud_users` v1:
    1) Catálogo de permisos.
    2) Rol administrador, asignación de permisos y usuario por defecto.
    """
    user_db = DATABASES[DatabaseKey.CRUD_USERS_V1]
    db_name = user_db.engine.url.database or DatabaseKey.CRUD_USERS_V1.value

    async with user_db.session() as session:
        crud_manager = CRUDManager(session)

        # 1. Primero los permisos
        created_permissions = await crud_users_v1.seed_default_permissions(
            crud_manager
        )
        if created_permissions:
            print_panel(
                title=f"Permisos inicializados en {db_name}",
                messages=created_permissions,
                style="check arrow",
            )

        # 2. Después el rol, sus enlaces y el usuario administrador
        created_admin = await crud_users_v1.seed_admin_user(crud_manager)
        if created_admin:
            print_panel(
                title=f"Administrador inicializado en {db_name}",
                messages=created_admin,
                style="check arrow",
            )
