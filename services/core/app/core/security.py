# ==============================================================================
# 🔐 SEGURIDAD Y AUTENTICACIÓN (security.py)
# 🛡️ Gestión de contraseñas (bcrypt) y tokens JWT
# ==============================================================================

# 📦 IMPORTACIONES
# ------------------------------------------------------------------------------
# Estándar
from datetime import datetime, timedelta, timezone
from typing import Any

# Terceros
import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

# Locales
from app.core.config import settings


# ⚙️ CONFIGURACIÓN DE HASHING
# ------------------------------------------------------------------------------
pwd_context = PasswordHash((BcryptHasher(),))


# 🔑 GESTIÓN DE CONTRASEÑAS
# ------------------------------------------------------------------------------
def get_password_hash(password: str) -> str:
    """Genera un hash seguro de una contraseña utilizando bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si una contraseña en texto plano coincide con su hash."""
    return pwd_context.verify(plain_password, hashed_password)


# 🎟️ GESTIÓN DE TOKENS JWT
# ------------------------------------------------------------------------------
def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Genera un token de acceso JWT firmado.

    Args:
        data: Datos (payload) que se incluirán en el token.
        expires_delta: Tiempo de expiración personalizado. Si es None,
            usa el valor configurado en `ACCESS_TOKEN_EXPIRE_MINUTES`.

    Returns:
        Token JWT codificado como cadena de texto.
    """
    to_encode = data.copy()
    current_time = datetime.now(timezone.utc)
    expire_time = current_time + (
        expires_delta
        or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode.update(
        {
            "exp": expire_time,
            "iat": current_time,
        }
    )

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.ALGORITHM,
    )


def decode_jwt(token: str) -> dict[str, Any]:
    """
    Decodifica y valida un token JWT retornando su payload.

    Raises:
        jwt.ExpiredSignatureError: Si el token ha expirado.
        jwt.InvalidTokenError: Si el token es inválido o fue alterado.
    """
    return jwt.decode(
        token,
        settings.SECRET_KEY.get_secret_value(),
        algorithms=[settings.ALGORITHM],
    )