## [Unreleased]

## [0.2.0] - 2026-12-14
### Added
- PostgreSQL 18: red interna `hic-cibus-backend` sin salida a internet,
  variables `POSTGRES_*` obligatorias, healthcheck y carpeta `initdb`.
- Acceso a PostgreSQL desde el equipo en desarrollo vía router TCP de
  Traefik (`127.0.0.1:5432`); en producción no se publica.

## [0.1.0] - 2026-12-13
### Added
- Traefik v3 como router: modo desarrollo (HTTP solo en local) y
  producción (HTTPS con Let's Encrypt, cabeceras de seguridad, TLS 1.2+).
- Estructura de compose: global por entorno (`compose.yaml` prod,
  `compose.dev.yaml` dev) y base + override por servicio.
- Guías rápidas de Docker y PostgreSQL en `docs/`.
- Script `sync_configs.sh` para enviar los secretos al servidor por SSH.