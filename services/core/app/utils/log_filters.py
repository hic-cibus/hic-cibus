"""
🔇 Filtros para el log de accesos de Uvicorn.

Evita que el healthcheck de Docker (cada 30 s) llene el log con líneas
`GET /health 200`. Las respuestas con error sí se siguen registrando.
"""

# ─────────────────
# 📦 Importaciones
# ─────────────────
import logging


# ────────────────────────────────────────────────
# 🔇 Filtro del healthcheck
# ────────────────────────────────────────────────
class SkipSuccessfulPath(logging.Filter):
    """Descarta las líneas de acceso a `path` que respondieron 200."""

    def __init__(self, path: str) -> None:
        super().__init__()
        self.path = path

    def filter(self, record: logging.LogRecord) -> bool:
        # Uvicorn registra: (cliente, método, ruta, versión HTTP, estado)
        args = record.args
        if isinstance(args, tuple) and len(args) == 5:
            return not (args[2] == self.path and args[4] == 200)
        return True


def silence_access_log(path: str) -> None:
    """Instala el filtro en el logger de accesos de Uvicorn (una sola vez)."""
    access_logger = logging.getLogger("uvicorn.access")
    if not any(
        isinstance(f, SkipSuccessfulPath) and f.path == path
        for f in access_logger.filters
    ):
        access_logger.addFilter(SkipSuccessfulPath(path))
