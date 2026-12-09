# Ye — agente musical

Ye conversa en español sobre música. AgentOS y la interfaz de Ye corren en tu computadora. Gemini genera las respuestas por internet.

El proyecto incluye las tres funciones requeridas:

- **Búsqueda web:** DuckDuckGo.
- **Scraping:** WebsiteTools abre y lee páginas web.
- **Base de conocimiento:** ChromaDB guarda localmente información musical de `knowledge/` y Gemini la convierte en vectores para recuperarla por significado.

## Requisitos

- Python 3.14, la versión usada en la demo
- Node.js y npm
- Una clave gratuita de Gemini API de [Google AI Studio](https://aistudio.google.com/app/apikey)
- Conexión a internet para Gemini, búsqueda web, scraping e indexación inicial de la base

La cuota gratuita tiene límites y Google indica que puede usar el contenido enviado para mejorar sus productos. No envíes información privada.
La base vectorial se guarda en `ye_knowledge_db/`. Al añadir archivos a `knowledge/`, vuelve a iniciar el backend para indexarlos.

## Cómo funciona la versión con interfaz propia

El navegador muestra la interfaz de Ye en Next.js. Cuando inicias sesión, Next.js crea una cookie HTTP-only firmada. El navegador no recibe la clave de AgentOS: las rutas privadas de Next.js la añaden en el servidor y se comunican con `http://127.0.0.1:7777`. Cada usuario recibe un `user_id` estable, y las consultas y cambios de sesiones se filtran por ese identificador.

El chat envía cada mensaje a `POST /agents/ye/runs` en modo SSE. La interfaz procesa eventos como `RunStarted`, `RunContent`, `ToolCallStarted`, `ToolCallCompleted`, `RunCompleted` y `RunError`; muestra el texto en vivo y una actividad resumida de herramientas. Las conversaciones se crean, listan, recuperan, renombran y eliminan usando la API de sesiones de AgentOS. Agno conserva los mensajes en SQLite (`ye_sessions.db`).

> El inicio de sesión es para una demostración local con un usuario configurado en `.env.local`; no es un sistema multiusuario de producción. Gemini sigue necesitando su propia clave de Google AI Studio y conexión a internet.

## Iniciar Ye en Windows

### 1. Descargar el proyecto y preparar Python

Abre PowerShell y ejecuta:

```powershell
git clone https://github.com/Jonaiker-gif/ye-agenteIA.git
cd ye-agenteIA
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si `python --version` muestra otra versión, usa la ruta a Python 3.14 al crear el entorno. Conserva abierta esta ventana en la raíz del proyecto.

### 2. Configurar la interfaz

Abre una segunda ventana de PowerShell en la carpeta del proyecto. En una instalación nueva, ejecuta:

```powershell
cd agent-ui
npm ci
Copy-Item .env.example .env.local
notepad .env.local
```

En `.env.local`, reemplaza los valores de ejemplo:

- `AGENTOS_SECURITY_KEY`: elige una clave privada para conectar el servidor de la interfaz con AgentOS.
- `APP_LOGIN_USER`: usuario con el que iniciarás sesión en Ye.
- `APP_LOGIN_PASSWORD`: contraseña para el inicio de sesión local.
- `APP_SESSION_SECRET`: una frase secreta aleatoria de al menos 32 caracteres, distinta de las otras claves.
- Deja `AGENTOS_URL=http://127.0.0.1:7777`.

Guarda el archivo. No compartas ni publiques `.env.local`.

### 3. Iniciar el backend

En la primera ventana, desde la raíz del proyecto, introduce la clave de Google AI Studio y la misma clave privada que configuraste en `AGENTOS_SECURITY_KEY`.

```powershell
$clave = Read-Host "Clave de Google AI Studio" -AsSecureString
$env:GOOGLE_API_KEY = [System.Net.NetworkCredential]::new("", $clave).Password.Trim()
$osClave = Read-Host "Clave privada de AgentOS" -AsSecureString
$env:OS_SECURITY_KEY = [System.Net.NetworkCredential]::new("", $osClave).Password
.\.venv\Scripts\python.exe agentos.py
```

Deja esta ventana abierta. AgentOS debe escuchar en `http://127.0.0.1:7777`.

### 4. Iniciar la interfaz

En la segunda ventana, dentro de `agent-ui`, ejecuta:

```powershell
npm run dev
```

Deja abierta la ventana y abre `http://localhost:3000`. Entra con el usuario y la contraseña que pusiste en `.env.local`. En una instalación nueva, el backend genera la base local a partir de `knowledge/` y guarda las nuevas conversaciones en SQLite.

## API y eventos que puedes explicar

- **API de agentes:** `GET /agents` comprueba el agente; `POST /agents/ye/runs` ejecuta Ye y entrega eventos SSE.
- **API de sesiones:** `GET /sessions` lista conversaciones del usuario; `POST /sessions` crea una; `GET /sessions/{id}/runs` recupera sus mensajes; `PATCH /sessions/{id}` cambia el título y `DELETE /sessions/{id}` elimina la conversación.
- **Eventos:** `RunStarted` indica que comenzó la ejecución; `RunContent` entrega fragmentos de respuesta; `ToolCallStarted` y `ToolCallCompleted` indican actividad de herramientas; `RunCompleted` termina correctamente; `RunError` señala un error.
- **Seguridad:** el inicio de sesión crea la cookie en el servidor. Las rutas Next.js validan esa sesión, añaden la clave de AgentOS y limitan el acceso a sesiones del mismo `user_id`.

Al cerrar PowerShell, las variables `GOOGLE_API_KEY` y `OS_SECURITY_KEY` desaparecen. Al reiniciar el backend, vuelve a ingresarlas y usa en `.env.local` la misma `OS_SECURITY_KEY` configurada allí.

## Prompts para la presentación

- «Recomiéndame música ecuatoriana y enlaza las fuentes que verificaste».
- «Arma una playlist para concentrarme con canciones tranquilas de distintos géneros».
- «¿Qué diferencia el pasillo del albazo? Explícamelo con ejemplos».
