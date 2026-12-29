"""
❤️ Endpoint de salud para el healthcheck de Docker.

Responde un JSON mínimo, sin renderizar la página de inicio. Se oculta de
/docs porque no es parte de la API pública, y sus respuestas correctas no
se registran en el log de accesos (ver app/utils/log_filters.py).
"""

from fastapi import APIRouter

HEALTH_PATH = "/health"

router = APIRouter()


@router.get(HEALTH_PATH, include_in_schema=False)
def health() -> dict[str, str]:
    """Indica que el proceso está vivo y atiende peticiones."""
    return {"status": "ok"}
