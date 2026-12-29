# Dependencias de la API (FastAPI)

| Paquete | Comando de instalación | Propósito |
| :--- | :--- | :--- |
| `fastapi[standard-no-fastapi-cloud-cli]` | `uv pip install "fastapi[standard-no-fastapi-cloud-cli]"` | Framework principal de la API junto con sus dependencias estándar (Uvicorn, FastAPI CLI, Pydantic, Jinja2 para las plantillas HTML, etc.), sin el cliente de FastAPI Cloud, que no se usa. |
| `pwdlib[bcrypt]` | `uv pip install "pwdlib[bcrypt]"` | Hashing y verificación segura de contraseñas con bcrypt (`app/core/security.py`). |
| `PyJWT` | `uv pip install PyJWT` | Generación, firma y validación de JSON Web Tokens (JWT) para autenticación. |
| `sqlmodel` | `uv pip install sqlmodel` | ORM basado en SQLAlchemy y Pydantic para interactuar con bases de datos SQL de forma tipada. |
| `sqlalchemy[asyncio]` | `uv pip install "sqlalchemy[asyncio]"` | Soporte asíncrono de SQLAlchemy (`create_async_engine`, `AsyncSession`); el extra instala `greenlet`, que no viene por defecto. |
| `asyncpg` | `uv pip install asyncpg` | Driver asíncrono de PostgreSQL usado en la URL `postgresql+asyncpg://`. |
| `pydantic-settings` | `uv pip install pydantic-settings` | Carga y validación de las variables de entorno en `app/core/config.py`. |
| `rich` | `uv pip install rich` | Paneles y mensajes con color en la consola (`app/utils/console.py`). |

## Instalación en un solo comando

```bash
uv pip install "fastapi[standard-no-fastapi-cloud-cli]" "pwdlib[bcrypt]" PyJWT sqlmodel "sqlalchemy[asyncio]" asyncpg pydantic-settings rich
uv pip freeze > requirements.txt
```

> `pydantic-settings` y `rich` ya llegan con el extra estándar de FastAPI, pero se instalan
> de forma explícita porque el código los importa directamente: así no dependen de
> lo que FastAPI decida incluir en el futuro.

> Se usa `standard-no-fastapi-cloud-cli` en lugar de `standard`: es el mismo
> conjunto sin `fastapi-cloud-cli` (despliegue en FastAPI Cloud), que además
> arrastra `sentry-sdk`, `rignore`, `fastar` y otros paquetes que la imagen no
> necesita. Si se ejecuta `uv pip freeze` sobre un entorno que tenga instalado
> `fastapi[standard]`, esos paquetes vuelven a aparecer en `requirements.txt`.
