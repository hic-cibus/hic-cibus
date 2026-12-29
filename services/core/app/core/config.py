"""
⚙️ config.py

Configuración centralizada de la aplicación mediante Pydantic Settings.
Carga y valida las variables de entorno necesarias para el entorno de
ejecución, seguridad JWT, bases de datos y registros iniciales (seed).
"""

# ─────────────────────────────────────────────────────────────────────────────
# 📦 Importaciones
# ─────────────────────────────────────────────────────────────────────────────
# 🐍 Librería estándar
from typing import Literal
from urllib.parse import quote_plus

# 🧩 Terceros
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# 🏠 Locales
from app.core.types import CodeStr, EmailStr, NameStr, PhoneE164Str


# ─────────────────────────────────────────────────────────────────────────────
# 🛠️ Esquema de configuración global
# ─────────────────────────────────────────────────────────────────────────────
class Settings(BaseSettings):
    """Variables de entorno y parámetros globales de la aplicación."""


    model_config = SettingsConfigDict(
        # 🔡 Distingue entre mayúsculas y minúsculas en nombres de variables
        case_sensitive=True,
        # 🙈 Ignora variables de entorno adicionales no declaradas aquí
        extra="ignore",
        # 🙈 Los errores de validación no muestran el valor recibido
        hide_input_in_errors=True,
    )

    # 🌍 Entorno de ejecución
    ENV: Literal["development", "staging", "production"]

    # 🏷️ Versión mostrada en /docs (la pasa el compose; 'dev' si no se indica)
    APP_VERSION: str = "dev"

    # 🔐 Seguridad y autenticación JWT
    SECRET_KEY: SecretStr
    # Solo algoritmos HMAC: impide configurar 'none' u otros por error
    ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(gt=0)

    # 🗄️ Base de datos para autenticación de usuarios (crud_users)
    AUTH_DB_HOST: str
    AUTH_DB_PORT: int = Field(default=5432, ge=1, le=65535)
    AUTH_DB_NAME: str
    AUTH_DB_USER: str
    AUTH_DB_PASSWORD: SecretStr

    # 👤 Usuario CRUD predeterminado (entidad User)
    CRUD_USER_USERNAME: str = Field(min_length=3, max_length=50)
    CRUD_USER_EMAIL: EmailStr
    CRUD_USER_PHONE: PhoneE164Str
    CRUD_USER_PASSWORD: SecretStr

    # 🛡️ Rol predeterminado asignado vía UserRole (entidad Role)
    CRUD_USER_ROLE_CODE: CodeStr = "ADMIN"
    CRUD_USER_ROLE_NAME: NameStr = "Administrador"
    CRUD_USER_ROLE_DESCRIPTION: str | None = (
        "Rol con acceso completo al sistema."
    )

    # ⚙️ Propiedades derivadas
    @property
    def db_echo(self) -> bool:
        """Activa los logs SQL solo en desarrollo."""
        return self.ENV == "development"

    @property
    def crud_users_db_url(self) -> SecretStr:
        """URL de conexión a crud_users (oculta al imprimirla)."""
        user = quote_plus(self.AUTH_DB_USER)
        password = quote_plus(self.AUTH_DB_PASSWORD.get_secret_value())
        host = self.AUTH_DB_HOST
        port = self.AUTH_DB_PORT
        db_name = self.AUTH_DB_NAME

        return SecretStr(
            f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db_name}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 🚀 Instancia global de configuración
# ─────────────────────────────────────────────────────────────────────────────
# Los campos obligatorios llegan desde las variables de entorno, no como
# argumentos: el analizador de tipos no lo sabe, de ahí el ignore.
settings = Settings()  # pyright: ignore[reportCallIssue]