# ────────────────
# 📦 Importaciones
# ────────────────
# Librería estándar
from collections.abc import Iterable, Sequence
from typing import Any, Literal, TypeVar, overload

# Librerías de terceros
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.base import ExecutableOption
from sqlmodel import SQLModel, select

# ────────────────
# 🏷️ Tipos genéricos
# ────────────────
ModelT = TypeVar("ModelT", bound=SQLModel)


# ────────────────────────────────────────────────
# 📚 Gestor CRUD genérico para modelos SQLModel
# ────────────────────────────────────────────────
class CRUDManager:
    """Gestor CRUD asíncrono que opera sobre cualquier modelo SQLModel."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _validate_fields(model: type[SQLModel], fields: Iterable[str]) -> None:
        """Verifica que todos los campos pertenezcan al esquema del modelo."""
        valid_fields = model.model_fields.keys()
        invalid_fields = [field for field in fields if field not in valid_fields]
        if invalid_fields:
            raise ValueError(
                f"Campos no válidos para '{model.__name__}': {', '.join(invalid_fields)}"
            )

    @overload
    async def get(
        self,
        model: type[ModelT],
        filters: dict[str, Any] | None = None,
        single_result: Literal[False] = False,
        load_options: Sequence[ExecutableOption] | None = None,
    ) -> list[ModelT]: ...

    @overload
    async def get(
        self,
        model: type[ModelT],
        filters: dict[str, Any] | None = None,
        single_result: Literal[True] = ...,
        load_options: Sequence[ExecutableOption] | None = None,
    ) -> ModelT | None: ...

    async def get(
        self,
        model: type[ModelT],
        filters: dict[str, Any] | None = None,
        single_result: bool = False,
        load_options: Sequence[ExecutableOption] | None = None,
    ) -> ModelT | list[ModelT] | None:
        """Obtiene uno o varios registros filtrados del modelo indicado."""
        stmt = select(model)

        if filters:
            self._validate_fields(model, filters.keys())
            for key, value in filters.items():
                stmt = stmt.where(getattr(model, key) == value)

        if load_options:
            stmt = stmt.options(*load_options)

        result = await self.session.execute(stmt)

        if single_result:
            return result.scalar_one_or_none()

        return list(result.scalars().all())

    async def add(self, instance: ModelT) -> ModelT:
        """Persiste una nueva instancia en la base de datos."""
        self.session.add(instance)

        try:
            await self.session.commit()
            await self.session.refresh(instance)
            return instance
        except Exception:
            await self.session.rollback()
            raise

    async def update(
        self,
        model: type[ModelT],
        filters: dict[str, Any],
        data: dict[str, Any],
        load_options: Sequence[ExecutableOption] | None = None,
    ) -> ModelT | list[ModelT] | None:
        """Actualiza los registros que coincidan con los filtros proporcionados."""
        if not filters:
            raise ValueError(
                "Debes proporcionar al menos un filtro para evitar actualizaciones masivas."
            )

        self._validate_fields(model, filters.keys() | data.keys())

        records = await self.get(
            model=model,
            filters=filters,
            single_result=False,
            load_options=load_options,
        )

        if not records:
            return None

        for record in records:
            for attr, value in data.items():
                setattr(record, attr, value)

        try:
            await self.session.commit()
            for record in records:
                await self.session.refresh(record)
        except Exception:
            await self.session.rollback()
            raise

        return records[0] if len(records) == 1 else records