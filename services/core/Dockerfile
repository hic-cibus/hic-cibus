# syntax=docker/dockerfile:1
# ==============================================================================
# 🐳 CORE (FastAPI + uv) - hic-cibus
# 🧱 Un solo Dockerfile, dos etapas finales:
#   dev  → recarga automática; el código llega por bind mount (compose.dev.yaml)
#   prod → código copiado en la imagen, usuario sin privilegios
# ==============================================================================
# 🚀 No se construye a mano: lo hace Docker Compose ('target' según el entorno)
#   docker compose -f compose.dev.yaml up -d --build core    # dev
#   docker compose up -d --build core                        # prod
# ==============================================================================

# 📌 Versiones fijadas (actualízalas a propósito, no por sorpresa)
ARG PYTHON_VERSION=3.14
ARG UV_VERSION=0.13.15


# ⚡ UV: binario oficial, solo para instalar dependencias
# ------------------------------------------------------------------------------
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv


# 🧱 BASE: Python + dependencias (capa compartida por dev y prod)
# ------------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim-trixie AS base

# Logs sin búfer · sin .pyc en ejecución · uv instala en el Python del sistema
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_SYSTEM_PYTHON=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Primero requirements.txt: si el código cambia, esta capa sigue en caché
COPY requirements.txt ./
RUN --mount=from=uv,source=/uv,target=/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    uv pip install -r requirements.txt

EXPOSE 8000


# 🌱 DEV: utilidades de depuración y recarga automática
# ------------------------------------------------------------------------------
FROM base AS dev

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl procps \
 && rm -rf /var/lib/apt/lists/*

# El código no se copia: compose.dev.yaml lo monta en /app
CMD ["fastapi", "dev", "main.py", "--host", "0.0.0.0", "--port", "8000"]


# 🌍 PROD: imagen final mínima
# ------------------------------------------------------------------------------
FROM base AS prod

# 👤 Usuario sin privilegios ni shell de acceso
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin core

# 🔒 Código propiedad de root: el proceso puede leerlo pero no modificarlo
COPY main.py ./
COPY app ./app

USER core

# 🔀 --proxy-headers + --forwarded-allow-ips: confía en X-Forwarded-* de Traefik
#    (el contenedor solo es accesible por las redes internas de Docker)
CMD ["fastapi", "run", "main.py", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
