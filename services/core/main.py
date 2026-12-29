# ==============================================================================
# ⚙️ API PRINCIPAL (Hic Cibus)
# 🚀 Punto de entrada de la aplicación FastAPI
# ==============================================================================

# 📦 IMPORTACIONES
# ------------------------------------------------------------------------------
# Estándar
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

# Terceros
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

# Locales
from app.api.v1.routers import HEALTH_PATH, home_static_dir, router
from app.core.config import settings
from app.database import (
    initialize_databases,
    seed_crud_users_db,
    close_databases,
)
from app.utils.log_filters import silence_access_log


# 🔄 CICLO DE VIDA (Lifespan)
# ------------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Gestiona los eventos de inicio y cierre de la aplicación FastAPI.

    Todo va dentro del 'try': si la inicialización o el seed fallan,
    los pools de conexiones se cierran igualmente.
    """
    # Aquí y no al importar: Uvicorn ya configuró sus loggers
    silence_access_log(HEALTH_PATH)

    try:
        await initialize_databases()
        await seed_crud_users_db()
        yield
    finally:
        await close_databases()


# ⚙️ INSTANCIA DE LA APLICACIÓN
# ------------------------------------------------------------------------------
app = FastAPI(
    title="Hic Cibus",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)


# 📁 ARCHIVOS ESTÁTICOS
# ------------------------------------------------------------------------------
app.mount(
    "/static",
    StaticFiles(directory=str(home_static_dir)),
    name="static",
)


# 🌐 ENRUTAMIENTO (Routers)
# ------------------------------------------------------------------------------
app.include_router(router)