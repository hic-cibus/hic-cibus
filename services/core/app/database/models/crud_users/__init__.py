"""
🗄️ Paquete versionado de modelos para la base de datos `crud_users`.

Expone los espacios de nombres por versión del esquema (v1, v2, etc.)
para mantener aislados sus metadatos y evitar colisiones entre versiones.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones de versiones
# ─────────────────────────────────────────────────────────────────────────────
from . import v1

# ─────────────────────────────────────────────────────────────────────────────
# 📤 Exportaciones públicas del paquete
# ─────────────────────────────────────────────────────────────────────────────
__all__ = [
    "v1",
]