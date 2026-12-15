"""
🗄️ Registro y configuración de las bases de datos del sistema
"""
# ─────────────────
# 📦 Importaciones
# ─────────────────
# 🐍 Estándar
from enum import StrEnum

# ⚙️ Configuración
from app.core.config import settings

# 🗄️ Gestor de base de datos
from app.database.manager import DatabaseManager

# ────────────────────────────────────────────────
# 🗄️ Metadatos de las bases de datos
# ────────────────────────────────────────────────
from app.database.models.crud_users import v1 as crud_users_v1



class DatabaseKey(StrEnum):
    """Identificadores lógicos de las bases de datos del sistema."""

    CRUD_USERS_V1 = "crud_users"


# ───────────────────────────────────────────────────
# 🗄️ Registro de bases de datos
# ───────────────────────────────────────────────────
DATABASES: dict[DatabaseKey, DatabaseManager] = {
    DatabaseKey.CRUD_USERS_V1: DatabaseManager(
        db_url=settings.crud_users_db_url,
        metadata=crud_users_v1.metadata,
        echo=settings.db_echo,
    ),
}

async def close_databases() -> None:
    """Cierra ordenadamente los pools de todas las bases de datos registradas."""
    for db in DATABASES.values():
        await db.close()