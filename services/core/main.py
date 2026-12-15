# ==============================================================================
# 🏥 API PRINCIPAL (Hic Cibus)
# 🚀 Punto de entrada de la aplicación FastAPI
# ==============================================================================

# 📦 IMPORTACIONES
# ------------------------------------------------------------------------------
# Estándar
from contextlib import asynccontextmanager

# Terceros
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

# Locales
from app.api.v1.routers import home_static_dir, router
from app.database import (
    initialize_databases,
    seed_crud_users_db,
    close_databases,
)


# 🔄 CICLO DE VIDA (Lifespan)
# ------------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona los eventos de inicio y cierre de la aplicación FastAPI."""
    await initialize_databases()
    await seed_crud_users_db()
    try:
        yield
    finally:
        await close_databases()


# ⚙️ INSTANCIA DE LA APLICACIÓN
# ------------------------------------------------------------------------------
app = FastAPI(
    title="Hic Cibus",
    version="0.1.0",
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