# 📝 Scripts de inicio de PostgreSQL

Los archivos `*.sql`, `*.sql.gz` y `*.sh` de esta carpeta se ejecutan **en orden
alfabético** y **solo la primera vez**, cuando el volumen `hic-cibus-postgres-data`
está vacío. Con una base ya creada se ignoran.

Usa un prefijo numérico para fijar el orden: `01-extensiones.sql`, `02-esquema.sql`…

Para volver a ejecutarlos en **desarrollo** (borra todos los datos):

```bash
docker compose -f compose.dev.yaml down
docker volume rm hic-cibus-postgres-data
docker compose -f compose.dev.yaml up -d
```

> ⚠️ No guardes aquí contraseñas: esta carpeta está en git.
