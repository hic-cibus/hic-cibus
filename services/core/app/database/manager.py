# ─────────────────
# 📦 Importaciones
# ─────────────────
# 🐍 Estándar
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

# 🧩 Terceros
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, SecretStr
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class DatabaseManager(BaseModel):
    """Esquema de configuración y gestión de conexiones asíncronas a la base de datos."""

    model_config = ConfigDict(
        # ✅ Permite tipos no nativos de Pydantic (ej. objetos de SQLAlchemy)
        arbitrary_types_allowed=True,
        # 🚫 Prohíbe pasar atributos extra no definidos en el modelo
        extra="forbid",
        # 🔒 Evita mutar la configuración después de crear el motor
        frozen=True,
    )

    # 🔑 Credenciales y metadatos
    db_url: SecretStr
    metadata: MetaData

    # ⚙️ Opciones configurables del motor (con valores seguros por defecto)
    echo: bool = False
    pool_size: int = Field(default=5, ge=1)
    max_overflow: int = Field(default=10, ge=0)
    pool_pre_ping: bool = True

    # 🔒 Atributos internos inicializados al instanciar el modelo
    _engine: AsyncEngine = PrivateAttr()
    _session_factory: async_sessionmaker[AsyncSession] = PrivateAttr()

    def model_post_init(self, __context: Any) -> None:
        self._engine = create_async_engine(
            self.db_url.get_secret_value(),
            echo=self.echo,
            pool_size=self.pool_size,
            max_overflow=self.max_overflow,
            pool_pre_ping=self.pool_pre_ping,
        )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Context manager para abrir sesiones manualmente (seeds, scripts, tareas)."""
        async with self._session_factory() as session:
            yield session

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Generador de sesiones listo para inyección de dependencias."""
        async with self._session_factory() as session:
            yield session

    async def close(self) -> None:
        """Cierra ordenadamente el pool de conexiones al apagar la aplicación."""
        await self._engine.dispose()