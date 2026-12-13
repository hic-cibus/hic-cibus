# 🚚 sync_configs.sh · Enviar secretos al servidor

El código llega al servidor con `git pull`. Los **secretos** (`.env`, `usersFile`…)
no están en git, y este script los envía por SSH desde tu equipo.

```
Tu equipo (carpeta de credenciales)          Servidor (repo clonado)
├── sync_configs.sh                           /home/<usuario>/hic-cibus/
├── sync.conf          ── scp por SSH ──▶     ├── .env                          (600)
├── .env                                      ├── services/traefik/auth/usersFile (600)
└── usersFile                                 └── .sync-backups/<fecha>/        (copias)
```

---

## ✅ Requisitos

| Dónde | Qué |
| :--- | :--- |
| Tu equipo | `bash`, `ssh` y `scp` (OpenSSH) |
| Servidor | Linux con el repo **clonado** (debe contener `compose.yaml`) |
| Servidor | Acceso SSH con clave y, para `--restart`, tu usuario en el grupo `docker` |

---

## ⚙️ Configuración (una sola vez)

### 1. Comprobar el acceso SSH

Debes poder entrar al servidor con tu clave:

```bash
ssh <usuario>@<dominio-o-ip>                              # puerto 22 y clave por defecto
ssh -p 2222 -i ~/.ssh/mi_clave <usuario>@<dominio-o-ip>   # puerto o clave distintos
```

Esos mismos datos van luego en `sync.conf` (paso 3). No hace falta configurar nada
más: el script reutiliza una sola conexión, así que la passphrase se pide **una vez**.

<details>
<summary>Alternativa: alias en <code>~/.ssh/config</code></summary>

Si prefieres no repetir usuario, puerto y clave, define un alias en `~/.ssh/config`:

```
Host hic-cibus
    HostName <dominio-o-ip-del-servidor>
    User <usuario>
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

y en `sync.conf` pon solo `REMOTE_SERVER="hic-cibus"` (sin `REMOTE_PORT` ni `SSH_KEY`).
</details>

### 2. Carpeta de credenciales (fuera del repo)

```bash
mkdir -p ~/secretos/hic-cibus && chmod 700 ~/secretos/hic-cibus
cd ~/secretos/hic-cibus

cp <repo>/scripts/send_to_server/sync_configs.sh .
cp <repo>/scripts/send_to_server/sync.conf.example sync.conf
chmod +x sync_configs.sh
```

Pon allí los archivos que vas a enviar y protégelos:

```bash
cp <ruta>/.env .env                 # .env de PRODUCCIÓN (a partir de .env.example)
htpasswd -cB usersFile admin        # usuario del dashboard de Traefik (bcrypt)
chmod 600 .env usersFile
```

> ⚠️ **Nunca** dentro del repo: los secretos no deben acabar en git.
> Si ejecutas el script desde `scripts/send_to_server/`, se detiene porque allí no hay `sync.conf`.

### 3. Rellenar `sync.conf`

```bash
REMOTE_SERVER="<usuario>@<dominio-o-ip>"         # los datos del paso 1
REMOTE_PROJECT_DIR="/home/<usuario>/hic-cibus"   # carpeta del repo en el servidor

# Opcionales (solo si no usas el puerto 22 o la clave por defecto):
# REMOTE_PORT="2222"
# SSH_KEY="~/.ssh/mi_clave"

FILE=".env -> .env"
FILE="usersFile -> services/traefik/auth/usersFile"
```

El script se niega a ejecutarse mientras queden `<marcadores>`.

---

## 🚀 Uso

> En los ejemplos, `<servidor>` es tu `REMOTE_SERVER` (`usuario@host`) y
> `<proyecto>` tu `REMOTE_PROJECT_DIR`. Si usas otro puerto o clave, añade
> `-p <puerto>` / `-i <clave>` a los comandos `ssh`.

```bash
cd ~/secretos/hic-cibus
./sync_configs.sh              # envía los archivos (no reinicia nada)
./sync_configs.sh --restart    # envía y aplica los cambios en el servidor
```

| Opción | Qué hace |
| :--- | :--- |
| `-r`, `--restart` | Tras enviar, ejecuta en el servidor `docker compose up -d && docker compose restart traefik` |
| `-c`, `--config <archivo>` | Usa otro archivo de configuración (por defecto, `sync.conf` junto al script) |
| `-v`, `--version` | Muestra la versión |
| `-h`, `--help` | Muestra la ayuda |

### ¿Con o sin `--restart`?

| Situación | Recomendación |
| :--- | :--- |
| Cambiaste el `.env` o el `usersFile` | `--restart`: si no, el servidor sigue con los valores antiguos |
| Primer despliegue (con Let's Encrypt) | Sin `--restart`, y después en el servidor: `docker compose up -d` |
| Has parado un servicio a propósito | Sin `--restart`: `up -d` lo volvería a arrancar |

> ℹ️ `restart traefik` deja todos los dominios sin servicio unos segundos.

### Varios servidores o entornos

Un `.conf` por servidor, cada uno en su carpeta con sus archivos:

```bash
./sync_configs.sh -c ~/secretos/hic-cibus-staging/sync.conf
```

Las rutas locales de `FILE` se buscan **en la carpeta del `.conf`** que uses.

### Cambio puntual sin editar `sync.conf`

Las variables de entorno mandan sobre el archivo (el script lo avisa en amarillo):

```bash
REMOTE_PROJECT_DIR=/opt/hic-cibus ./sync_configs.sh
```

---

## 📦 Añadir un archivo nuevo

Una línea `FILE` más en `sync.conf`, sin tocar el script:

```bash
FILE="<ruta local> -> <destino en el servidor>"
```

| Ejemplo | Resultado |
| :--- | :--- |
| `FILE=".env -> .env"` | `./.env` → `<proyecto>/.env` |
| `FILE=".env.prod -> .env"` | Renombra al enviar |
| `FILE="bot.toml -> services/bot/config/bot.toml"` | Crea `services/bot/config/` si no existe |
| `FILE=".env"` | Forma corta: misma ruta a los dos lados |

**Reglas del destino:**
- Es la ruta del **archivo** (no de una carpeta), relativa a `REMOTE_PROJECT_DIR`.
- Solo letras, números y `. _ - /`: sin espacios, sin `..` y sin empezar por `/`.
- No puede estar dentro de `.sync-backups/`.

Los archivos se envían **en el orden** en que aparecen.

> ⚠️ `--restart` solo reinicia Traefik. Si el archivo nuevo lo lee otro servicio,
> reinícialo a mano: `ssh <servidor> 'cd <proyecto> && docker compose restart <servicio>'`.

---

## 🔍 Qué hace, paso a paso

1. **Lee `sync.conf`** sin ejecutarlo: solo admite líneas `CLAVE="valor"`, y lo demás se ignora con un aviso.
2. **Valida en local**:
   - no quedan marcadores y los caracteres son seguros;
   - **todos** los archivos existen y no son enlaces simbólicos.

   Si algo falla, no envía nada.
3. **Muestra el plan**: servidor, proyecto, el origen de cada valor y la carpeta de copias.
4. **Comprueba el servidor** con una sola conexión:
   - la carpeta existe y contiene `compose.yaml`;
   - ningún destino es un enlace simbólico ni una carpeta.
5. **Por cada archivo**:
   1. 💾 copia el actual a `.sync-backups/<fecha>/`;
   2. crea el destino vacío con permisos **600**;
   3. lo envía con `scp`;
   4. vuelve a aplicar `chmod 600`.
6. **Limpia las copias** y conserva las 5 últimas ejecuciones.
7. Con `--restart`, **aplica los cambios**. Sin él, te muestra el comando que falta.

Si algo falla a mitad, se detiene y te dice cómo deshacer lo ya enviado.

---

## 💾 Copias de seguridad y cómo deshacer

Cada ejecución guarda los archivos que va a sobrescribir en:

```
<proyecto>/.sync-backups/AAAAMMDD-HHMMSS/   (permisos 700/600, ignorado por git)
```

```bash
# Ver las copias
ssh <servidor> 'ls -1 <proyecto>/.sync-backups/'

# Deshacer un envío completo (el script muestra este comando con la fecha exacta)
ssh <servidor> 'cd <proyecto> && cp -rp .sync-backups/<fecha>/. .'

# Restaurar un único archivo
ssh <servidor> 'cd <proyecto> && cp -p .sync-backups/<fecha>/.env .env'
```

Después de restaurar, aplica los cambios: `docker compose up -d && docker compose restart traefik`.

> ℹ️ Deshacer solo restaura los archivos que **ya existían**. Si el envío creó
> un archivo nuevo, bórralo a mano.

---

## 🩺 Errores frecuentes

| Mensaje | Solución |
| :--- | :--- |
| `No existe el archivo de configuración` | Crea `sync.conf` junto al script a partir de `sync.conf.example` |
| `conserva el marcador de la plantilla` | Sustituye los `<…>` de `sync.conf` |
| `El archivo '…' no existe en …` | El archivo no está junto a `sync.conf`, o la ruta de `FILE` está mal |
| `… es un enlace simbólico` | Usa el archivo real, no un enlace |
| `caracteres no permitidos` | Quita espacios o símbolos de la ruta de destino |
| `No se pudo conectar con …` | Revisa `REMOTE_SERVER`, `REMOTE_PORT` y `SSH_KEY` en `sync.conf`, y prueba a mano: `ssh [-p <puerto>] [-i <clave>] <servidor> 'echo OK'` |
| `REMOTE_PORT debe ser un número…` / `No existe … la clave SSH_KEY` | Corrige el puerto o la ruta de la clave en `sync.conf` |
| `La carpeta … no existe en el servidor` | Clona el repo en el servidor o corrige `REMOTE_PROJECT_DIR` |
| `no parece el repo de hic-cibus` | `REMOTE_PROJECT_DIR` no apunta a la raíz del repo (falta `compose.yaml`) |
| `Error al aplicar los cambios` | En el servidor: `docker compose ps` y `docker compose logs traefik`. Comprueba que tu usuario está en el grupo `docker` |
| `Permiso denegado` al ejecutar | `chmod +x sync_configs.sh` |

---

## 🔒 Seguridad

- **Los secretos viven fuera del repo**; `sync.conf` y `.sync-backups/` están en `.gitignore`.
- **Permisos 600** en el servidor desde el primer momento: los archivos nunca son legibles por otros usuarios.
- **Nada de la configuración se ejecuta**:
  - `sync.conf` solo se lee;
  - todo lo que llega al servidor pasa una lista blanca de caracteres y va escapado.
- **Destinos confinados** al proyecto: no se aceptan rutas absolutas ni `..`.
- **Comprobaciones antes de tocar nada**: si el servidor no es el esperado, no se envía ningún archivo.
- **Nunca pegues aquí** el contenido de `sync.conf` ni de los secretos. En el repo solo va la plantilla, con marcadores.
