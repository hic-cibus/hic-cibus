from fastapi import APIRouter

from .health.router import HEALTH_PATH
from .health.router import router as health_router
from .home.router import STATIC_DIR as home_static_dir
from .home.router import router as home_router

__all__ = ["router", "home_static_dir", "HEALTH_PATH"]

router = APIRouter()
router.include_router(home_router)
router.include_router(health_router)