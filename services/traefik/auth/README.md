# Configuración de `usersFile` para la autenticación del dashboard de Traefik

El archivo `usersFile` contiene los usuarios y contraseñas (en hash) que Traefik usa para la autenticación básica (Basic Auth) del dashboard en **producción**.

> En **desarrollo** no hace falta: el middleware de dev (`dynamic/dev/middlewares.toml`) ya incluye el usuario `admin` / `admin`.

⚠️ `usersFile` contiene credenciales reales: está ignorado por git (ver `.gitignore` de esta carpeta) y **nunca** debe subirse al repositorio. `usersFile.example` solo muestra el formato.

## Pasos para configurar el `usersFile`

1. **Instalar `htpasswd`**

   - Fedora / RHEL:

     ```bash
     sudo dnf install httpd-tools
     ```

   - Debian / Ubuntu:

     ```bash
     sudo apt update
     sudo apt install apache2-utils
     ```

   - Sin instalar nada (con Docker):

     ```bash
     docker run --rm httpd:2.4-alpine htpasswd -nB admin
     ```

     Pide la contraseña y muestra la línea `usuario:hash`, que puedes copiar en el `usersFile`.

2. **Generar las credenciales**

   Se usa bcrypt (`-B`), más seguro que el formato por defecto (`$apr1$`, basado en MD5).

   - Crear el archivo con el primer usuario (ejemplo: `admin`):

     ```bash
     htpasswd -cB ./services/traefik/auth/usersFile admin
     ```

     > **Nota:** la opción `-c` crea un archivo nuevo y sobrescribe el existente. Úsala solo la primera vez.

   - Añadir más usuarios después:

     ```bash
     htpasswd -B ./services/traefik/auth/usersFile otro_usuario
     ```

   > **Nota:** `htpasswd` pedirá la contraseña dos veces para confirmarla.

3. **Comprobar que git lo ignora**

   ```bash
   git check-ignore -v services/traefik/auth/usersFile
   ```

   Debe mostrar la regla que lo ignora. Si no muestra nada, **no hagas commit**.
