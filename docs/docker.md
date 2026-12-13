# 🐳 Guía rápida de Docker · hic-cibus

Comandos prácticos para el día a día, en desarrollo (tu equipo) y en producción
(servidor). Copia, ajusta el `<marcador>` y ejecuta.

---

## ⚙️ 0. Preparación (una vez por terminal)

Define `dc` según el entorno. Así **todos los comandos de esta guía son iguales
en dev y en prod**, y funcionan desde cualquier subcarpeta del repo:

```bash
# 🌱 Desarrollo (tu equipo)
dc() { docker compose -f "$(git rev-parse --show-toplevel)/compose.dev.yaml" "$@"; }

# 🌍 Producción (servidor)
dc() { docker compose -f "$(git rev-parse --show-toplevel)/compose.yaml" "$@"; }
```

> 💡 Para no repetirlo, añade la línea de tu entorno a `~/.bashrc` (o `~/.zshrc`).
> Si no quieres la función, sustituye `dc` por `docker compose -f compose.dev.yaml`
> (dev) o `docker compose` (prod), siempre desde la raíz del repo.

| Marcador | Ejemplos |
| :--- | :--- |
| `<servicio>` | `traefik`, `whoami` (dev) · futuros: `postgres`, `api`, `bot` |
| `<contenedor>` | nombre de `docker ps` (p. ej. `traefik`) |

---

## 🚀 1. Stack del proyecto (Docker Compose)

| Acción | Comando |
| :--- | :--- |
| Levantar todo | `dc up -d` |
| Levantar un servicio | `dc up -d <servicio>` |
| Estado de los servicios | `dc ps` |
| Parar sin borrar | `dc stop [<servicio>]` |
| Reiniciar (p. ej. tras cambiar un `.toml` estático) | `dc restart <servicio>` |
| Recrear tras cambiar el compose o el `.env` | `dc up -d --force-recreate <servicio>` |
| Actualizar imágenes y recrear | `dc pull && dc up -d` |
| Bajar todo (borra contenedores y redes) | `dc down` |
| Ver la configuración final (variables ya resueltas) | `dc config` |
| Validar sin imprimir | `dc config -q && echo OK` |
| Listar servicios definidos | `dc config --services` |

> ⚠️ `dc down -v` **borra también los volúmenes**: en prod eso incluye los
> certificados de Let's Encrypt (`hic-cibus-traefik-certificates`).

### 🧪 Un servicio de forma aislada (sin el global)

```bash
# dev
docker compose -f services/<servicio>/compose.base.yaml \
               -f services/<servicio>/compose.dev.yaml \
               --env-file .env.dev up -d
# prod: cambia compose.dev.yaml → compose.prod.yaml y .env.dev → .env
```

---

## 📜 2. Logs

| Acción | Comando |
| :--- | :--- |
| Seguir los logs de un servicio | `dc logs -f <servicio>` |
| Últimas 100 líneas | `dc logs --tail=100 <servicio>` |
| Solo los últimos 10 minutos | `dc logs --since=10m <servicio>` |
| Todo el stack a la vez | `dc logs -f --tail=50` |
| Filtrar errores | `dc logs <servicio> 2>&1 \| grep -iE 'error\|warn'` |
| Guardar en un archivo | `dc logs --no-color <servicio> > <servicio>_$(date +%F).log` |

---

## 🔍 3. Inspección y diagnóstico

| Acción | Comando |
| :--- | :--- |
| Contenedores activos | `docker ps` |
| Todos (también parados) | `docker ps -a` |
| Solo los de hic-cibus | `docker ps -a --filter label=com.docker.compose.project=hic-cibus` |
| Vista compacta | `docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'` |
| Estado del healthcheck | `docker inspect -f '{{.State.Health.Status}}' <contenedor>` |
| Motivo de un *unhealthy* | `docker inspect -f '{{range .State.Health.Log}}{{.Output}}{{end}}' <contenedor>` |
| Consumo de CPU y RAM | `docker stats --no-stream` |
| Variables de entorno del contenedor | `dc exec <servicio> env` |
| Puertos publicados | `docker port <contenedor>` |
| Montajes (volúmenes y archivos) | `docker inspect -f '{{json .Mounts}}' <contenedor>` |

### 💻 Entrar en un contenedor

```bash
dc exec <servicio> sh                 # shell interactiva (sh vale en imágenes Alpine)
dc exec <servicio> <comando>          # un único comando, p. ej.: dc exec traefik traefik version
dc run --rm <servicio> sh             # contenedor temporal, aunque el servicio esté parado
```

> 💡 Añade `-T` a `dc exec` cuando redirijas la entrada o la salida
> (`< archivo`, `> archivo`, pipes) o lo uses en scripts.

---

## 🚦 4. Traefik (comprobaciones rápidas)

```bash
# ¿Responde un dominio? (sin tocar /etc/hosts; cambia el Host)
curl -sI -H 'Host: whoami.localhost' http://127.0.0.1              # dev
curl -sI https://<dominio>                                          # prod

# Dashboard / API (dev: admin/admin · prod: usuario de auth/usersFile)
curl -s -u admin:admin http://traefik.localhost/api/http/routers   # routers activos
curl -s -u admin:admin http://traefik.localhost/api/overview       # resumen

# Ping interno (el mismo que usa el healthcheck)
dc exec traefik traefik healthcheck --ping

# Errores de configuración o de certificados
dc logs traefik 2>&1 | grep -iE 'level=error|acme|certificate'
```

| Síntoma | Causa habitual |
| :--- | :--- |
| `404 page not found` | Ningún router coincide: revisa el `Host(...)`, `traefik.enable=true` y que el contenedor esté en la red `hic-cibus-proxy` |
| `401` | Falta la autenticación o es incorrecta (`auth-basic`) |
| `502 Bad Gateway` | Traefik llega a la red pero no al puerto: revisa `loadbalancer.server.port` |
| El router no aparece en el dashboard | El contenedor no tiene `name: hic-cibus` (lo filtra `constraints`) |

---

## 🌐 5. Redes

| Acción | Comando |
| :--- | :--- |
| Listar | `docker network ls` |
| Ver qué contenedores hay en una red | `docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' hic-cibus-proxy` |
| Conectar un contenedor (temporal) | `docker network connect <red> <contenedor>` |
| Desconectar | `docker network disconnect <red> <contenedor>` |
| Crear a mano (solo pruebas) | `docker network create <red>` |
| Eliminar | `docker network rm <red>` |

> ℹ️ `hic-cibus-proxy` la crea el compose de Traefik; no hace falta crearla a mano.
> Los demás servicios la declaran con `external: true`.

---

## 💾 6. Volúmenes

| Acción | Comando |
| :--- | :--- |
| Listar | `docker volume ls` |
| Ver los detalles (ruta en el host) | `docker volume inspect <volumen>` |
| Eliminar (⚠️ datos perdidos) | `docker volume rm <volumen>` |

### Copia de seguridad y restauración de un volumen

```bash
# 📦 Backup → ./<volumen>_AAAA-MM-DD.tgz
V=<volumen>   # p. ej. hic-cibus-traefik-certificates
docker run --rm -v "$V":/data:ro -v "$PWD":/backup alpine \
  tar czf "/backup/${V}_$(date +%F).tgz" -C /data .

# ♻️ Restaurar (para antes el servicio que lo usa)
docker run --rm -v "$V":/data -v "$PWD":/backup alpine \
  tar xzf "/backup/<archivo>.tgz" -C /data
```

---

## 🖼️ 7. Imágenes

| Acción | Comando |
| :--- | :--- |
| Listar | `docker images` |
| Descargar o actualizar las del stack | `dc pull` |
| Eliminar una imagen | `docker rmi <imagen>` |
| Ver la versión que usa un servicio | `dc images` |

---

## 🧹 8. Limpieza (revisa antes de confirmar)

| Acción | Comando |
| :--- | :--- |
| Ver cuánto ocupa Docker | `docker system df` |
| Contenedores parados | `docker container prune` |
| Imágenes sin etiqueta (*dangling*) | `docker image prune` |
| Imágenes que no usa ningún contenedor | `docker image prune -a` |
| Caché de builds | `docker builder prune` |
| Redes sin uso | `docker network prune` |

> ⚠️ Evita `docker system prune --volumes` y `docker volume prune` si no sabes
> qué volúmenes hay: pueden borrar bases de datos o certificados.
> 🛑 Y en una máquina con otros proyectos, cualquier `prune` afecta a **todos**.
