# 🐘 Guía rápida de PostgreSQL · hic-cibus

Conectarse, consultar, hacer copias de seguridad y diagnosticar la base de datos
del proyecto, en desarrollo y en producción.

> 🔜 El servicio `postgres` aún no está en el repo. Esta guía supone lo previsto:
> servicio `postgres` en `services/postgres/`, red interna `hic-cibus-backend` y
> credenciales en `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`
> (`.env.dev` / `.env`). Si cambia algún nombre, actualízalo aquí.

---

## ⚙️ 0. Preparación (una vez por terminal)

```bash
# 🌱 Desarrollo  ·  🌍 Producción: cambia compose.dev.yaml → compose.yaml
dc() { docker compose -f "$(git rev-parse --show-toplevel)/compose.dev.yaml" "$@"; }

# 🐘 psql interactivo dentro del contenedor (usa sus propias credenciales)
pg()  { dc exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"' sh "$@"; }

# 🤖 psql no interactivo: para -c, archivos y pipes
pgq() { dc exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"' sh "$@"; }
```

> 💡 Añádelas a `~/.bashrc` para tenerlas siempre (ver también `docs/docker.md`).
> Las funciones leen usuario y base **del propio contenedor**: no escribes
> contraseñas y no quedan en el historial de la terminal.

Comprueba que el servicio está listo:

```bash
dc ps postgres                                                 # debe estar (healthy)
dc exec postgres sh -c 'pg_isready -U "$POSTGRES_USER"'        # → accepting connections
```

---

## 🔌 1. Formas de conectarse

| Método | Cuándo usarlo | Requiere |
| :--- | :--- | :--- |
| **A.** `docker exec` | Siempre: el más rápido y seguro | Nada |
| **B.** Contenedor cliente temporal | Probar la conexión **por red**, como lo hará la API | Nada |
| **C.** Desde tu equipo (`psql`, DBeaver…) | Clientes gráficos y herramientas locales | Puerto publicado + cliente instalado |

### A. Dentro del contenedor

```bash
pg                                   # consola interactiva
pg -d <otra_db>                      # otra base de datos (el último -d manda)
```

Sin las funciones:

```bash
docker compose -f compose.dev.yaml exec postgres \
  sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

### B. Cliente temporal en la red interna

Se conecta por el nombre del servicio (`postgres`), igual que la API:

```bash
docker run --rm -it --network hic-cibus-backend postgres:18-alpine \
  psql -h postgres -U <usuario> -d <base>       # pide la contraseña
```

> Si falla aquí pero **A** funciona, el problema es de red: comprueba que el
> servicio está en `hic-cibus-backend` (`docker network inspect hic-cibus-backend`).

### C. Desde tu equipo (solo desarrollo)

Entra por **Traefik**: en dev publica `127.0.0.1:5432` (solo localhost) y un
router TCP lo reenvía a postgres. En producción no se publica.

```
psql (tu equipo) → 127.0.0.1:5432 → Traefik [entrypoint postgres] → postgres:5432
```

Requisitos: Traefik levantado, y postgres en la red `hic-cibus-proxy` con sus
etiquetas `traefik.tcp.*` (en su `compose.dev.yaml`).

```bash
psql -h 127.0.0.1 -p 5432 -U <usuario> -d <base>                    # pide la contraseña
psql "postgresql://<usuario>@127.0.0.1:5432/<base>"                 # misma conexión, como URL
```

> 💡 Para no escribir la contraseña cada vez, usa `~/.pgpass` (`chmod 600`):
> `127.0.0.1:5432:<base>:<usuario>:<contraseña>`
> Instalar el cliente: Fedora `sudo dnf install postgresql` · Debian/Ubuntu `sudo apt install postgresql-client`.
>
> Si **A** funciona pero **C** no: `dc ps traefik` (¿healthy?) y
> `dc logs traefik | grep -i postgres` (¿existe el router TCP?).

---

## ⚡ 2. Consultas rápidas sin entrar en la consola

```bash
pgq -c "SELECT version();"                       # una consulta
pgq -c "\dt"                                     # un meta-comando
pgq -At -c "SELECT count(*) FROM <tabla>;"       # solo el valor (para scripts)
pgq --csv -c "SELECT * FROM <tabla>;" > <tabla>.csv     # exportar a CSV
pgq < script.sql                                 # ejecutar un archivo .sql
pgq -v ON_ERROR_STOP=1 -1 < migracion.sql        # todo o nada: se detiene y deshace al primer error
```

---

## 💾 3. Copias de seguridad y restauración

### Backup

```bash
mkdir -p backups

# 📦 Formato custom (comprimido; recomendado para restaurar con pg_restore)
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/hic-cibus_$(date +%F_%H%M).dump"

# 📄 SQL plano comprimido (legible; se restaura con psql)
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  | gzip > "backups/hic-cibus_$(date +%F_%H%M).sql.gz"

# 🧱 Solo el esquema (sin datos)
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --schema-only' \
  > backups/esquema.sql
```

> 🛑 Los backups contienen datos reales: no los subas al repo
> (añade `backups/` al `.gitignore` antes de crearlos).

### Restaurar

```bash
# Desde .dump (borra y recrea los objetos que hay en el backup)
dc exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < backups/<archivo>.dump

# Desde .sql.gz
gunzip -c backups/<archivo>.sql.gz | pgq -v ON_ERROR_STOP=1
```

> ⚠️ Restaurar sobrescribe datos. Para la API antes (`dc stop api`) y, en
> producción, haz un backup justo antes de restaurar.

### Copiar producción → desarrollo

```bash
# En el servidor
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > prod.dump
# En tu equipo
scp <usuario>@<servidor>:<ruta_repo>/prod.dump backups/
dc exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < backups/prod.dump
```

---

## 🩺 4. Diagnóstico

```bash
# Conexiones activas
pgq -c "SELECT pid, usename, application_name, client_addr, state, now() - query_start AS duracion
        FROM pg_stat_activity WHERE datname = current_database();"

# Consultas que llevan más de 1 minuto
pgq -c "SELECT pid, now() - query_start AS duracion, left(query, 80) AS consulta
        FROM pg_stat_activity WHERE state = 'active' AND now() - query_start > interval '1 minute';"

# Cancelar una consulta (suave) / cerrar la conexión (fuerte)
pgq -c "SELECT pg_cancel_backend(<pid>);"
pgq -c "SELECT pg_terminate_backend(<pid>);"

# Tamaño de la base y de las tablas más grandes
pgq -c "SELECT pg_size_pretty(pg_database_size(current_database()));"
pgq -c "SELECT relname AS tabla, pg_size_pretty(pg_total_relation_size(relid)) AS tamano
        FROM pg_statio_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 10;"

# Logs del servidor
dc logs --tail=100 postgres
```

| Síntoma | Causa habitual |
| :--- | :--- |
| `password authentication failed` | Cambiaste `POSTGRES_PASSWORD` **después** de crear el volumen: la contraseña solo se aplica la primera vez. Cámbiala con `ALTER USER` |
| `role "..." does not exist` / `database "..." does not exist` | Igual: las variables `POSTGRES_*` solo se leen con el volumen vacío |
| `Connection refused` (método C) | El puerto no está publicado o el servicio no está *healthy* |
| `could not translate host name "postgres"` | El cliente no está en la red `hic-cibus-backend` |

---

## 📖 5. Chuleta de `psql`

| Comando | Descripción |
| :--- | :--- |
| `\l` | Listar las bases de datos |
| `\c <base>` | Cambiar de base de datos |
| `\dn` | Listar los esquemas |
| `\dt` · `\dt+` | Listar las tablas (+ con su tamaño) |
| `\d <tabla>` | Ver las columnas, índices y claves de una tabla |
| `\di` · `\dv` · `\df` | Índices · vistas · funciones |
| `\du` | Usuarios y roles |
| `\x auto` | Vista vertical automática para filas anchas |
| `\timing on` | Mostrar cuánto tarda cada consulta |
| `\i archivo.sql` | Ejecutar un archivo (ruta **dentro** del contenedor) |
| `\e` | Editar la última consulta en el editor |
| `\conninfo` | Ver a qué estás conectado |
| `\?` · `\h <SQL>` | Ayuda de meta-comandos · ayuda de un comando SQL |
| `\q` | Salir |
