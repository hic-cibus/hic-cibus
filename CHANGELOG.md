## [Unreleased]

## [0.3.0] - 2026-12-29
### Added
- Servicio core: API FastAPI (Python 3.14) publicada por Traefik en
  `CORE_DOMAIN`, con página de inicio y documentación en `/docs`.
- Base de datos de usuarios en PostgreSQL con modelos RBAC (usuarios,
  roles y permisos); al arrancar crea las tablas y carga en una sola
  transacción los permisos, el rol ADMIN y el administrador inicial
  (`CORE_ADMIN_*`), sin duplicar datos en los siguientes arranques.
- Endpoint `/health` para el healthcheck de Docker, sin líneas en el log
  cuando responde bien.
- Imagen Docker multi-etapa: desarrollo con recarga automática y
  producción con usuario sin privilegios y sistema de archivos de solo
  lectura.
- Variable opcional `CORE_VERSION` para la versión mostrada en `/docs`.

### Security
- Los secretos (contraseña de la base de datos, clave JWT) no aparecen
  en logs ni en mensajes de error de configuración.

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