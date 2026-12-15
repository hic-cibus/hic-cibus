"""
🧩 Tipos personalizados validados con Pydantic v2.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
from typing import Annotated

from pydantic import BeforeValidator, StringConstraints


# ─────────────────────────────────────────────────────────────────────────────
# 🔧 Validadores auxiliares
# ─────────────────────────────────────────────────────────────────────────────
def _to_upper(value: object) -> object:
    """Normaliza cadenas a mayúsculas antes de validar restricciones."""
    return value.upper() if isinstance(value, str) else value


# ─────────────────────────────────────────────────────────────────────────────
# 🏷️ Tipos de dominio
# ─────────────────────────────────────────────────────────────────────────────
CodeStr = Annotated[
    str,
    BeforeValidator(_to_upper),
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=30,
        pattern=r"^[A-Z0-9_]+$",
    ),
]

EmailStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=6,    # Mínimo válido, ej: a@b.co
        max_length=100,
        pattern=r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    ),
]

HashedStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=255,
    ),
]

NameStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

PhoneE164Str = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=7,    # '+' seguido de al menos 6 dígitos
        max_length=16,   # '+' seguido de hasta 15 dígitos (estándar E.164)
        pattern=r"^\+[1-9][0-9]{6,14}$",
    ),
]