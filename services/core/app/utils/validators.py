"""
✅ validators.py

Funciones auxiliares de validación estructural y narrowing de tipos.
"""

# ─────────────────
# 📦 Importaciones
# ─────────────────
# 🐍 Librería estándar
from typing import Any, TypeGuard


# ────────────────────────────────────────────────
# 🔍 Validadores de estructuras de datos
# ────────────────────────────────────────────────
def is_list_of_tuples_with_n_elements(
    obj: object,
    n: int,
) -> TypeGuard[list[tuple[Any, ...]]]:
    """
    Verifica si `obj` es una lista compuesta exclusivamente por tuplas
    de longitud exacta `n`.

    Ejemplos:
        >>> is_list_of_tuples_with_n_elements([(1, 2), (3, 4)], 2)
        True
        >>> is_list_of_tuples_with_n_elements([(1,), (2, 3)], 2)
        False
        >>> is_list_of_tuples_with_n_elements("no es una lista", 2)
        False
    """
    if n < 0 or not isinstance(obj, list):
        return False

    return all(isinstance(item, tuple) and len(item) == n for item in obj)