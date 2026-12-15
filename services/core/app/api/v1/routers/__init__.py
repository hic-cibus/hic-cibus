from fastapi import APIRouter

from .home.router import STATIC_DIR as home_static_dir
from .home.router import router as home_router

__all__ = ["router", "home_static_dir"]

router = APIRouter()
router.include_router(home_router, tags=["Home"])