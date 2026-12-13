#!/bin/bash

# ==============================================================================
# Script: sync_configs.sh
# Descripción: Automatiza el despliegue de archivos locales a servidores remotos.
# Proyecto: hic-cibus
# Versión: 1.4.0
# Fecha de modificación: 2026-12-12
# ==============================================================================
# 📋 Uso: copia este script a tu carpeta de credenciales (fuera del repo), junto a
#    sync.conf (creado desde sync.conf.example) y los archivos a enviar. No lo
#    edites: el servidor, la carpeta y la lista de archivos (FILE) están en sync.conf.
# ==============================================================================

SCRIPT_VERSION="1.4.0"

# ==============================================================================
# Definición de colores para una terminal más legible
# ==============================================================================
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ==============================================================================
# Manejo de Argumentos (Flags)
# ==============================================================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/sync.conf"
RESTART=false

show_help() {
    echo -e "${BLUE}Uso:${NC} ./sync_configs.sh [opciones]"
    echo -e "Opciones:"
    echo -e "  -c, --config <archivo>  Usa otro archivo de configuración (por defecto: sync.conf junto al script)."
    echo -e "  -r, --restart           Aplica los cambios en el servidor tras el envío."
    echo -e "  -v, --version           Muestra la versión del script."
    echo -e "  -h, --help              Muestra este mensaje de ayuda."
    echo -e "\nLas variables de entorno (REMOTE_SERVER, REMOTE_PROJECT_DIR, REMOTE_PORT, SSH_KEY)"
    echo -e "tienen prioridad sobre el archivo."
}

while [ $# -gt 0 ]; do
    case "$1" in
        -v|--version)
            echo -e "${YELLOW}sync_configs.sh versión ${SCRIPT_VERSION}${NC}"
            exit 0
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        -r|--restart)
            RESTART=true
            ;;
        -c|--config)
            if [ -z "${2:-}" ]; then
                echo -e "${RED}❌ Error: ${YELLOW}$1${RED} necesita la ruta de un archivo.${NC}"
                exit 1
            fi
            CONFIG_FILE="$(realpath -m -- "$2")"   # ruta absoluta antes del 'cd'
            shift
            ;;
        --config=*)
            CONFIG_FILE="$(realpath -m -- "${1#*=}")"
            ;;
        *)
            echo -e "${RED}❌ Opción desconocida: ${YELLOW}$1${NC}"
            echo -e "Usa ${BLUE}-h${NC} para ver la ayuda."
            exit 1
            ;;
    esac
    shift
done

# ==============================================================================
# Configuración (se lee de sync.conf; no hace falta editar este script)
# ==============================================================================
# Claves de valor único. Cualquier otra línea del archivo se ignora con un aviso.
CONFIG_KEYS=("REMOTE_SERVER" "REMOTE_PROJECT_DIR")   # obligatorias
OPTIONAL_KEYS=("REMOTE_PORT" "SSH_KEY")              # opcionales (sin alias SSH)
ALL_KEYS=("${CONFIG_KEYS[@]}" "${OPTIONAL_KEYS[@]}")

# Origen de cada valor (para mostrarlo): "sync.conf" o "variable de entorno"
declare -A CONFIG_SOURCE=()
for key in "${ALL_KEYS[@]}"; do
    [ -n "${!key:-}" ] && CONFIG_SOURCE[$key]="variable de entorno"
done

# 💾 Copias de seguridad en el servidor: REMOTE_PROJECT_DIR/.sync-backups/<fecha>/
BACKUP_DIR=".sync-backups"
BACKUP_KEEP=5                                   # ejecuciones que se conservan
BACKUP_TS="$(date +%Y%m%d-%H%M%S)"

# 🛡️ Caracteres permitidos (lista blanca): nada que una terminal pueda interpretar
SAFE_HOST_RE='^[A-Za-z0-9._@][A-Za-z0-9._@-]*$'  # usuario@host o alias; sin '-' inicial
SAFE_PATH_RE='^[A-Za-z0-9._/-]+$'               # rutas del servidor: sin espacios ni símbolos

# Archivos a enviar (claves FILE, en el orden del archivo)
LOCAL_FILES=()    # ruta local (relativa a la carpeta de sync.conf, o absoluta)
REMOTE_FILES=()   # ruta de destino, relativa a REMOTE_PROJECT_DIR
CONFIG_ERRORS=0

# Procesa una línea FILE="<local> -> <destino>" (o FILE="<ruta>" si coinciden).
add_file_entry() {
    local value=$1 where=$2 local_path remote_path

    if [[ "$value" == *"->"* ]]; then
        local_path="${value%%->*}"
        remote_path="${value#*->}"
    else
        local_path="$value"
        remote_path="$value"
    fi
    # Quitar espacios al principio y al final
    local_path="${local_path#"${local_path%%[![:space:]]*}"}";   local_path="${local_path%"${local_path##*[![:space:]]}"}"
    remote_path="${remote_path#"${remote_path%%[![:space:]]*}"}"; remote_path="${remote_path%"${remote_path##*[![:space:]]}"}"

    if [ -z "$local_path" ] || [ -z "$remote_path" ]; then
        echo -e "${RED}❌ ${where}: FILE incompleto. Formato: ${YELLOW}FILE=\"<local> -> <destino>\"${NC}"
        CONFIG_ERRORS=1; return
    fi
    if [[ "${local_path}${remote_path}" == *[\<\>]* ]]; then
        echo -e "${RED}❌ ${where}: FILE conserva un marcador de la plantilla: ${YELLOW}${value}${NC}"
        CONFIG_ERRORS=1; return
    fi
    # El destino debe quedar DENTRO del proyecto: relativo, sin '..' y sin barra final
    if [[ "$remote_path" == /* || "$remote_path" == */ || "/${remote_path}/" == *"/../"* ]]; then
        echo -e "${RED}❌ ${where}: destino no válido ${YELLOW}'${remote_path}'${RED}: debe ser una ruta de archivo relativa a REMOTE_PROJECT_DIR, sin '..'.${NC}"
        CONFIG_ERRORS=1; return
    fi
    # Solo caracteres seguros: el destino viaja a la terminal del servidor
    if [[ ! "$remote_path" =~ $SAFE_PATH_RE ]]; then
        echo -e "${RED}❌ ${where}: destino ${YELLOW}'${remote_path}'${RED} con caracteres no permitidos (solo letras, números, . _ - /).${NC}"
        CONFIG_ERRORS=1; return
    fi
    # No sobrescribir las copias de seguridad
    if [[ "$remote_path" == "$BACKUP_DIR" || "$remote_path" == "$BACKUP_DIR"/* ]]; then
        echo -e "${RED}❌ ${where}: el destino no puede estar dentro de ${YELLOW}${BACKUP_DIR}/${NC}"
        CONFIG_ERRORS=1; return
    fi

    LOCAL_FILES+=("$local_path")
    REMOTE_FILES+=("$remote_path")
}

# Lee solo líneas CLAVE="valor" de las claves admitidas.
# No usa 'source': el contenido del archivo nunca se ejecuta como código.
load_config() {
    local file=$1 line key value n=0

    if [ ! -f "$file" ]; then
        echo -e "${RED}❌ Error: No existe el archivo de configuración ${YELLOW}'${file}'${RED}.${NC}"
        echo -e "   Créalo junto al script a partir de la plantilla del repo:"
        echo -e "   ${BLUE}cp <repo>/scripts/send_to_server/sync.conf.example sync.conf${NC}"
        echo -e "   y rellena sus valores."
        exit 1
    fi

    while IFS= read -r line || [ -n "$line" ]; do
        n=$((n + 1))
        line="${line%$'\r'}"                                   # tolera finales de línea de Windows
        [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue         # comentarios y líneas vacías

        if [[ "$line" =~ ^[[:space:]]*([A-Z_]+)[[:space:]]*=[[:space:]]*\"([^\"]*)\"[[:space:]]*(#.*)?$ ]] ||
           [[ "$line" =~ ^[[:space:]]*([A-Z_]+)[[:space:]]*=[[:space:]]*\'([^\']*)\'[[:space:]]*(#.*)?$ ]] ||
           [[ "$line" =~ ^[[:space:]]*([A-Z_]+)[[:space:]]*=[[:space:]]*([^[:space:]#\"\']*)[[:space:]]*(#.*)?$ ]]; then
            key="${BASH_REMATCH[1]}"
            value="${BASH_REMATCH[2]}"
        else
            echo -e "${YELLOW}⚠️  ${file##*/}:${n}: línea no válida, se ignora.${NC}"
            continue
        fi

        # FILE puede repetirse: cada línea añade un archivo
        if [ "$key" = "FILE" ]; then
            add_file_entry "$value" "${file##*/}:${n}"
            continue
        fi

        if [[ " ${ALL_KEYS[*]} " != *" ${key} "* ]]; then
            echo -e "${YELLOW}⚠️  ${file##*/}:${n}: clave desconocida ${key}, se ignora.${NC}"
            continue
        fi

        # Las variables de entorno tienen prioridad sobre el archivo
        if [ -z "${!key:-}" ]; then
            printf -v "$key" '%s' "$value"
            CONFIG_SOURCE[$key]="${file##*/}"
        fi
    done < "$file"
}

# Comprueba que la configuración está completa y sin marcadores de la plantilla.
validate_config() {
    local key errors=$CONFIG_ERRORS i

    for key in "${CONFIG_KEYS[@]}"; do
        if [ -z "${!key:-}" ]; then
            echo -e "${RED}❌ Error: Falta ${YELLOW}${key}${RED} en la configuración.${NC}"
            errors=1
        elif [[ "${!key}" == *"<"* || "${!key}" == *">"* ]]; then
            echo -e "${RED}❌ Error: ${YELLOW}${key}${RED} conserva el marcador de la plantilla: ${YELLOW}${!key}${NC}"
            errors=1
        fi
    done

    # Opcionales: puerto y clave SSH (solo se validan si se definen)
    if [ -n "${REMOTE_PORT:-}" ]; then
        if [[ ! "$REMOTE_PORT" =~ ^[0-9]{1,5}$ ]] || [ "$REMOTE_PORT" -lt 1 ] || [ "$REMOTE_PORT" -gt 65535 ]; then
            echo -e "${RED}❌ Error: ${YELLOW}REMOTE_PORT${RED} debe ser un número entre 1 y 65535.${NC}"
            errors=1
        fi
    fi
    if [ -n "${SSH_KEY:-}" ]; then
        [[ "$SSH_KEY" == "~/"* ]] && SSH_KEY="${HOME}/${SSH_KEY#\~/}"   # expandir ~/
        if [[ "$SSH_KEY" == *"<"* || "$SSH_KEY" == *">"* ]]; then
            echo -e "${RED}❌ Error: ${YELLOW}SSH_KEY${RED} conserva el marcador de la plantilla: ${YELLOW}${SSH_KEY}${NC}"
            errors=1
        elif [ ! -f "$SSH_KEY" ] || [ ! -r "$SSH_KEY" ]; then
            echo -e "${RED}❌ Error: No existe o no se puede leer la clave ${YELLOW}SSH_KEY=${SSH_KEY}${NC}"
            errors=1
        fi
    fi

    # (si conserva un <marcador> ya se avisó arriba: no repetir el error)
    if [ -n "${REMOTE_SERVER:-}" ] && [[ "$REMOTE_SERVER" != *[\<\>]* && ! "$REMOTE_SERVER" =~ $SAFE_HOST_RE ]]; then
        echo -e "${RED}❌ Error: ${YELLOW}REMOTE_SERVER${RED} no válido: solo letras, números y . _ - @ (sin '-' al inicio).${NC}"
        errors=1
    fi

    if [ -n "${REMOTE_PROJECT_DIR:-}" ]; then
        if [[ "$REMOTE_PROJECT_DIR" != /* ]]; then
            echo -e "${RED}❌ Error: ${YELLOW}REMOTE_PROJECT_DIR${RED} debe ser una ruta absoluta (empezar por /).${NC}"
            errors=1
        elif [[ "$REMOTE_PROJECT_DIR" != *[\<\>]* ]] && [[ ! "$REMOTE_PROJECT_DIR" =~ $SAFE_PATH_RE || "${REMOTE_PROJECT_DIR}/" == *"/../"* ]]; then
            echo -e "${RED}❌ Error: ${YELLOW}REMOTE_PROJECT_DIR${RED} con caracteres no permitidos (solo letras, números, . _ - /, sin '..').${NC}"
            errors=1
        fi
    fi

    if [ "${#LOCAL_FILES[@]}" -eq 0 ] && [ "$CONFIG_ERRORS" -eq 0 ]; then
        echo -e "${RED}❌ Error: No hay ningún archivo que enviar. Añade al menos una línea ${YELLOW}FILE=\"<local> -> <destino>\"${NC}"
        errors=1
    fi

    # Comprobar TODOS los archivos locales antes de enviar ninguno
    for i in "${!LOCAL_FILES[@]}"; do
        if [ -L "${LOCAL_FILES[$i]}" ]; then
            # Un enlace podría apuntar a otra cosa (p. ej. ~/.ssh/id_ed25519) y subirla sin querer
            echo -e "${RED}❌ Error: ${YELLOW}'${LOCAL_FILES[$i]}'${RED} es un enlace simbólico; usa el archivo real.${NC}"
            errors=1
        elif [ ! -f "${LOCAL_FILES[$i]}" ]; then
            echo -e "${RED}❌ Error: El archivo ${YELLOW}'${LOCAL_FILES[$i]}'${RED} no existe en ${YELLOW}$(pwd)${RED}.${NC}"
            errors=1
        fi
    done

    [ "$errors" -eq 0 ] || exit 1
}

load_config "$CONFIG_FILE"

# Las rutas locales de FILE se resuelven desde la carpeta de sync.conf
cd "$(dirname "$CONFIG_FILE")" || exit 1

validate_config
REMOTE_PROJECT_DIR="${REMOTE_PROJECT_DIR%/}"   # sin barra final

# ==============================================================================
# Opciones de conexión (sin necesidad de alias en ~/.ssh/config)
# ==============================================================================
# 🔁 Reutilizar UNA conexión para todo el script: la contraseña o passphrase se
#    pide una sola vez aunque haya varias llamadas a ssh/scp por archivo.
mkdir -p -m 700 "${HOME}/.ssh"
SSH_OPTS=(-o ControlMaster=auto -o "ControlPath=${HOME}/.ssh/cm-sync-%C" -o ControlPersist=60s)
SCP_OPTS=("${SSH_OPTS[@]}")

# 🔌 Puerto (ojo: ssh usa -p y scp usa -P)
if [ -n "${REMOTE_PORT:-}" ]; then
    SSH_OPTS+=(-p "$REMOTE_PORT")
    SCP_OPTS+=(-P "$REMOTE_PORT")
fi

# 🔑 Clave concreta: usar solo esa (no probar todas las del agente)
if [ -n "${SSH_KEY:-}" ]; then
    SSH_OPTS+=(-i "$SSH_KEY" -o IdentitiesOnly=yes)
    SCP_OPTS+=(-i "$SSH_KEY" -o IdentitiesOnly=yes)
fi

# ==============================================================================
# Funciones
# ==============================================================================

# Ejecuta un comando en el servidor. '--' impide que el host se lea como opción.
# Todo lo que se interpola ya pasó la lista blanca y además va con printf '%q'.
remote() {
    ssh "${SSH_OPTS[@]}" -- "$REMOTE_SERVER" "$1"
}

# Comprobaciones en el servidor ANTES de enviar nada (una sola conexión):
#   - REMOTE_PROJECT_DIR es el repo de hic-cibus (tiene compose.yaml)
#   - ningún destino es un enlace simbólico ni una carpeta
remote_preflight() {
    local dir_q i dest_q checks=""
    dir_q="$(printf '%q' "$REMOTE_PROJECT_DIR")"

    for i in "${!REMOTE_FILES[@]}"; do
        dest_q="$(printf '%q' "${REMOTE_FILES[$i]}")"
        checks+="if [ -L ${dest_q} ]; then echo \"ENLACE ${dest_q}\"; exit 12; fi; "
        checks+="if [ -d ${dest_q} ]; then echo \"CARPETA ${dest_q}\"; exit 13; fi; "
    done

    local output rc
    output="$(remote "cd ${dir_q} 2>/dev/null || exit 10; [ -f compose.yaml ] || exit 11; ${checks}exit 0")"
    rc=$?
    case $rc in
        0)  return 0 ;;
        10) echo -e "${RED}❌ Error: La carpeta ${YELLOW}${REMOTE_PROJECT_DIR}${RED} no existe en el servidor (¿clonaste el repo?).${NC}" ;;
        11) echo -e "${RED}❌ Error: ${YELLOW}${REMOTE_PROJECT_DIR}${RED} no parece el repo de hic-cibus: no contiene compose.yaml.${NC}" ;;
        12) echo -e "${RED}❌ Error: En el servidor, el destino ${YELLOW}${output#ENLACE }${RED} es un enlace simbólico. No se sobrescribe.${NC}" ;;
        13) echo -e "${RED}❌ Error: En el servidor, el destino ${YELLOW}${output#CARPETA }${RED} es una carpeta.${NC}" ;;
        255) echo -e "${RED}❌ Error: No se pudo conectar con ${YELLOW}${REMOTE_SERVER}${RED} (revisa ~/.ssh/config y la red).${NC}" ;;
        *)  echo -e "${RED}❌ Error: Falló la comprobación en el servidor (código ${rc}).${NC}" ;;
    esac
    return 1
}

# Envía un archivo al servidor: copia de seguridad, envío y permisos 600.
send_file() {
    local local_path=$1
    local remote_rel=$2
    local remote_file="${REMOTE_PROJECT_DIR}/${remote_rel}"
    local dir_q rel_q reldir_q bak_q

    # './' delante de rutas relativas: scp nunca las confunde con una opción (-x) ni con un host (a:b)
    [[ "$local_path" == /* ]] || local_path="./${local_path}"

    dir_q="$(printf '%q' "$REMOTE_PROJECT_DIR")"
    rel_q="$(printf '%q' "$remote_rel")"
    reldir_q="$(printf '%q' "$(dirname "$remote_rel")")"
    bak_q="$(printf '%q' "${BACKUP_DIR}/${BACKUP_TS}")"

    echo -e "${BLUE}➡️  Enviando ${YELLOW}'${2}'${BLUE} ← ${YELLOW}'${1}'${BLUE}...${NC}"

    # 📁 Preparar en el servidor (umask 077: todo lo que se cree nace con permisos 600/700):
    #    1. no seguir enlaces simbólicos   2. carpeta de destino
    #    3. 💾 copia de seguridad del archivo actual, si existe (nunca se pisa una copia ya hecha)
    #    4. crear el archivo vacío con 600 ANTES de enviar: nunca es legible por otros
    if ! remote "umask 077 && cd ${dir_q} && [ ! -L ${rel_q} ] && mkdir -p ${reldir_q} && \
if [ -f ${rel_q} ] && [ ! -e ${bak_q}/${rel_q} ]; then mkdir -p ${bak_q}/${reldir_q} && cp -p ${rel_q} ${bak_q}/${rel_q} && chmod 600 ${bak_q}/${rel_q}; fi && \
touch ${rel_q} && chmod 600 ${rel_q}"; then
        echo -e "${RED}❌ Error: No se pudo preparar ${YELLOW}'${remote_file}'${RED} en el servidor.${NC}"
        return 1
    fi

    # Enviar el archivo con scp ('--': nada de lo que sigue se interpreta como opción)
    if ! scp -q "${SCP_OPTS[@]}" -- "$local_path" "${REMOTE_SERVER}:${remote_file}"; then
        echo -e "${RED}❌ Error: Falló la transferencia de ${YELLOW}'${1}'${RED}.${NC}"
        return 2
    fi

    # 🔒 Reafirmar permisos (por si scp los cambió al escribir)
    if ! remote "chmod 600 ${dir_q}/${rel_q}"; then
        echo -e "${RED}❌ Error: No se pudieron ajustar los permisos de ${YELLOW}'${remote_file}'${RED}.${NC}"
        return 3
    fi
    echo -e "${GREEN}✅ '${2}' enviado · 🔒 permisos 600${NC}"
    return 0
}

# Borra las copias más antiguas y deja solo las BACKUP_KEEP últimas ejecuciones.
prune_backups() {
    local dir_q bakdir_q
    dir_q="$(printf '%q' "$REMOTE_PROJECT_DIR")"
    bakdir_q="$(printf '%q' "$BACKUP_DIR")"
    remote "cd ${dir_q}/${bakdir_q} 2>/dev/null || exit 0; \
ls -1d [0-9]*-[0-9]* 2>/dev/null | sort | head -n -${BACKUP_KEEP} | xargs -r rm -rf --" \
        || echo -e "${YELLOW}⚠️  No se pudieron limpiar las copias antiguas de ${BACKUP_DIR}/.${NC}"
}

# ==============================================================================
# Ejecución Principal
# ==============================================================================

echo -e "${YELLOW}🚀 Iniciando proceso de despliegue (v${SCRIPT_VERSION})${NC}"
echo -e "   🖥️  Servidor:  ${YELLOW}${REMOTE_SERVER}${NC}  (${CONFIG_SOURCE[REMOTE_SERVER]})"
[ -n "${REMOTE_PORT:-}" ] && echo -e "   🔌 Puerto:    ${YELLOW}${REMOTE_PORT}${NC}  (${CONFIG_SOURCE[REMOTE_PORT]})"
[ -n "${SSH_KEY:-}" ]     && echo -e "   🔑 Clave:     ${YELLOW}${SSH_KEY}${NC}  (${CONFIG_SOURCE[SSH_KEY]})"
echo -e "   📁 Proyecto:  ${YELLOW}${REMOTE_PROJECT_DIR}${NC}  (${CONFIG_SOURCE[REMOTE_PROJECT_DIR]})"
echo -e "   ⚙️  Config:    ${CONFIG_FILE}"
echo -e "   💾 Copias:    ${BACKUP_DIR}/${BACKUP_TS}/ (se conservan las ${BACKUP_KEEP} últimas)"
for key in "${ALL_KEYS[@]}"; do
    if [ "${CONFIG_SOURCE[$key]:-}" = "variable de entorno" ]; then
        echo -e "   ${YELLOW}⚠️  ${key} viene de una variable de entorno, no de sync.conf.${NC}"
    fi
done
echo

# 🔍 Comprobar el servidor antes de tocar nada
if ! remote_preflight; then
    echo -e "\n${YELLOW}⚠️  No se ha enviado nada.${NC}"
    exit 1
fi

# Procesar los archivos, en el orden de sync.conf
for i in "${!LOCAL_FILES[@]}"; do
    # Si ocurre un error, se interrumpe el script
    if ! send_file "${LOCAL_FILES[$i]}" "${REMOTE_FILES[$i]}"; then
        echo -e "\n${YELLOW}⚠️  Proceso interrumpido. Revisa el error arriba.${NC}"
        if [ "$i" -gt 0 ]; then
            echo -e "   Algunos archivos ya se enviaron. Para volver atrás, en el servidor:"
            echo -e "   ${BLUE}cd ${REMOTE_PROJECT_DIR} && cp -rp ${BACKUP_DIR}/${BACKUP_TS}/. .${NC}"
        fi
        exit 1
    fi
done

echo -e "\n${GREEN}🎉 ¡Todas las transferencias se completaron con éxito!${NC}"
echo -e "   💾 Para deshacer, en el servidor: ${BLUE}cd ${REMOTE_PROJECT_DIR} && cp -rp ${BACKUP_DIR}/${BACKUP_TS}/. .${NC}"
prune_backups

# ==============================================================================
# Aplicar los cambios en el servidor
# ==============================================================================
# - .env              → 'up -d' recrea los contenedores cuyas variables cambiaron
# - usersFile y otros → Traefik los lee al arrancar: hace falta 'restart traefik'
APPLY_CMD="docker compose up -d && docker compose restart traefik"

if [ "$RESTART" = true ]; then
    echo -e "\n${BLUE}🔄 Aplicando cambios en ${YELLOW}${REMOTE_PROJECT_DIR}${BLUE}...${NC}"
    if remote "cd $(printf '%q' "$REMOTE_PROJECT_DIR") && ${APPLY_CMD}"; then
        echo -e "${GREEN}✅ Cambios aplicados.${NC}"
    else
        echo -e "${RED}❌ Error al aplicar los cambios. Revisa en el servidor: ${YELLOW}docker compose ps${NC}"
        exit 1
    fi
else
    echo -e "\n${YELLOW}ℹ️  Los cambios aún NO están aplicados. Ejecuta de nuevo con ${BLUE}--restart${YELLOW} o, en el servidor:${NC}"
    echo -e "   cd ${REMOTE_PROJECT_DIR} && ${APPLY_CMD}"
fi