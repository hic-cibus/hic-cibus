"""
🗄️ Fachada pública del paquete de base de datos.

Centraliza las funciones del ciclo de vida (inicialización y seed),
las dependencias inyectables para FastAPI y el gestor CRUD.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
from .crud import CRUDManager
from .databases import (
    UserCrudDep,
    seed_crud_users_db,
    get_user_auth_session,
    get_user_crud,
    initialize_databases,
    close_databases
)
from .manager import DatabaseManager
from .registry import DATABASES, DatabaseKey


# ─────────────────────────────────────────────────────────────────────────────
# 📤 Exportaciones públicas del paquete
# ─────────────────────────────────────────────────────────────────────────────
__all__ = [
    # 🚀 Ciclo de vida y datos iniciales (lifespan en main.py)
    "initialize_databases",
    "close_databases",
    "seed_crud_users_db",
    # 🧭 Dependencias para FastAPI (routers)
    "UserCrudDep",
    "get_user_crud",
    "get_user_auth_session",
    # 🛠️ Gestor e infraestructura
    "CRUDManager",
    "DatabaseManager",
    "DATABASES",
    "DatabaseKey",
]