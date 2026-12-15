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
from pydantic import Field, SecretStr, computed_field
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
    )

    # 🌍 Entorno de ejecución
    ENV: Literal["development", "staging", "production"]

    # 🔐 Seguridad y autenticación JWT
    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_DAYS: int = Field(gt=0)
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

    # ⚙️ Propiedades computadas
    @computed_field
    @property
    def db_echo(self) -> bool:
        """Activa los logs SQL solo en desarrollo."""
        return self.ENV == "development"
    
    @computed_field
    @property
    def crud_users_db_url(self) -> str:
        user = quote_plus(self.AUTH_DB_USER)
        password = quote_plus(self.AUTH_DB_PASSWORD.get_secret_value())
        host = self.AUTH_DB_HOST
        port = self.AUTH_DB_PORT
        db_name = self.AUTH_DB_NAME

        return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db_name}"


# ─────────────────────────────────────────────────────────────────────────────
# 🚀 Instancia global de configuración
# ─────────────────────────────────────────────────────────────────────────────
settings = Settings()