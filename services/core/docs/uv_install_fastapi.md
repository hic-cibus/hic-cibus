# Manual de Uso de `uv`: Entornos Virtuales e Instalación Manual

Este manual detalla el flujo de trabajo manual con `uv` para inicializar un entorno virtual, instalar dependencias a la antigua (pero a velocidad extrema), levantar una aplicación con FastAPI y configurar las guías oficiales para agentes de IA con `library-skills`.

## 1. Instalación Global de `uv`
`uv` se instala una única vez a nivel del sistema operativo. No se instala dentro de los proyectos.

Puedes instalarlo utilizando el gestor de paquetes de Python tradicional:
```bash
pip install uv
```
*Nota: Cierra y vuelve a abrir tu terminal, o recarga tu shell, para que el sistema reconozca el nuevo comando `uv` globalmente.*

---

## 2. Creación y Activación del Entorno Virtual
En lugar de usar el clásico `python -m venv .venv`, utilizamos `uv` para generar el entorno en milisegundos.

Dirígete a la carpeta de tu proyecto y ejecuta:
```bash
uv venv
```
Esto creará automáticamente una carpeta oculta llamada `.venv` que contendrá un intérprete de Python aislado.

**Activar el entorno virtual:**
Aunque comandos como `uv run` detectan el entorno automáticamente, para trabajar cómodamente en la terminal a la manera tradicional, puedes activarlo así:

```bash
source .venv/bin/activate
```

*Sabrás que está activado porque verás `(.venv)` al principio del prompt de tu terminal.*

---

## 3. Instalación Manual de FastAPI
Para instalar paquetes directamente en el entorno virtual, usamos el subcomando `uv pip`, que actúa como un reemplazo exacto del `pip` tradicional.

```bash
uv pip install "fastapi[standard]"
```
**¿Qué pasa internamente?** 
`uv` detecta automáticamente que el entorno `.venv` está activo (o presente en el directorio) y dirige la instalación de FastAPI (junto con Uvicorn, Starlette, Pydantic, etc.) hacia allí, sin afectar tu sistema global.

---

## 4. Guardar las Dependencias (Generar requirements.txt)
Una vez instalado FastAPI, debes guardar el registro de las dependencias para poder usarlo en tu `Dockerfile` o compartir el proyecto.

```bash
uv pip freeze > requirements.txt
```

---

## 5. Configurar Guías de Sintaxis Moderna para Agentes de IA (`library-skills`)
Para que tu agente de IA (GitHub Copilot, Claude Code, Cursor, etc.) escriba código con la sintaxis más actual de Python y FastAPI (Pydantic v2, tipado moderno, `Annotated`, CLI nativa), usamos `library-skills`.

No necesitas instalar esta herramienta ni en tu entorno virtual ni de forma global; se ejecuta de manera aislada con `uvx` (equivalente a `npx`).

**Requisito previo:** Debes estar ubicado en la **carpeta raíz exacta del proyecto** donde ya creaste `.venv` e instalaste FastAPI, para que la herramienta pueda detectar los paquetes en `site-packages`.

Ejecuta:
```bash
uvx library-skills
```

**Flujo en el menú interactivo:**
1. La herramienta detectará automáticamente tu entorno `.venv` y listará las skills disponibles dentro de tus dependencias (por ejemplo, `fastapi` y `typer`).
2. Usa las flechas del teclado para situarte sobre **`fastapi`** y presiona la **barra espaciadora (`Space`)** para marcarla.
3. Presiona **`Enter`** para confirmar la instalación.
4. Cuando pregunte si deseas copiar la habilidad base (`Copy Library Skills tool skill`), presiona **`Enter`** para que el agente también sepa cómo actualizar o verificar las skills en el futuro.

**¿Qué genera en tu proyecto?**
Creará la carpeta `.agents/skills/` con los archivos y enlaces simbólicos correspondientes:
* `.agents/skills/fastapi` (enlazado a los archivos de documentación oficial dentro de `.venv`).
* `.agents/skills/library-skills` (habilidad base de gestión).

**Nota sobre Git:**
* Puedes subir la carpeta `.agents/` a tu repositorio de Git sin problema. Los enlaces simbólicos son relativos y se resolverán automáticamente en cualquier equipo en cuanto se instalen las dependencias del proyecto.
* Mantén siempre `.venv/` dentro de tu archivo `.gitignore`.

---

## 6. Configuración en VS Code (Intérprete y Agent Skills)

### A. Enlazar el entorno virtual `.venv`
Para que VS Code reconozca los paquetes instalados y ofrezca autocompletado y validación de tipos moderna:
1. Presiona `Ctrl + Shift + P` (o `Cmd + Shift + P` en Mac).
2. Busca y selecciona **Python: Select Interpreter**.
3. Elige el intérprete de tu entorno local: `./.venv/bin/python`.

### B. Activar `.agents/skills/` en VS Code (GitHub Copilot)
1. **Abre la carpeta raíz exacta:** Asegúrate de abrir en VS Code la carpeta que contiene directamente a `.agents` en su primer nivel.
2. **Habilita Agent Skills:** Presiona `Ctrl + ,` (o `Cmd + ,` en Mac) para abrir **Settings**, busca `agent skills` y marca la casilla **Chat: Use Agent Skills**.
3. **Usa el modo Agent:** Abre el panel de chat (`Ctrl + Alt + I`) y cambia el selector de modo en la parte inferior a **Agent**.
4. **Verifica la detección:** Pregunta en el chat *"¿Qué skills tienes disponibles en este proyecto?"*. El asistente deberá mencionar `fastapi` y `library-skills`.

*Nota para otros agentes:* **Claude Code** detecta `.agents/skills/` de forma automática desde la raíz del proyecto. En herramientas como **Cursor**, **Cline** o **Roo Code**, si no lo leen por defecto, agrega en su archivo de reglas (`.cursorrules` o `.clinerules`) la instrucción de consultar `.agents/skills/fastapi/` antes de escribir código de FastAPI.