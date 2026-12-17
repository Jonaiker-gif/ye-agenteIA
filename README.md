# Ye · agente musical con LangChain

Práctica #3: agente en español sobre música ecuatoriana y otros artistas. Usa
`create_agent`, RAG con PostgreSQL/pgvector, una herramienta de iTunes, Supabase Auth
y memoria persistente de LangGraph. La interfaz propia es Next.js.

**Aplicación publicada:** https://ye-agenteia.onrender.com

El código entregado y el despliegue de Render utilizan la rama principal `main`.

**Demostración:** [video de producción, 67 segundos](docs/ye-demostracion-produccion.mp4)

La cuenta del docente se entrega por separado; sus credenciales no se publican en
este repositorio. El [registro de verificación](docs/verification.md) documenta las
pruebas de RAG, catálogo, sesiones y aislamiento realizadas contra la URL pública.

## Arquitectura

```mermaid
flowchart LR
  U[Usuario] --> UI[Next.js: registro, chat e historial]
  UI -->|Registro y validación de identidad| A[Supabase Auth]
  UI -->|JWT en cookie HTTP-only y proxy servidor| API[FastAPI]
  API -->|Validar JWT con Auth| A
  API --> LC[LangChain create_agent]
  LC --> G[Google Gemini]
  LC --> R[Herramienta buscar_conocimiento]
  R --> V[(Supabase PostgreSQL: pgvector 768)]
  LC --> T[Herramienta buscar_catalogo_itunes]
  T --> IT[iTunes Search API]
  LC --> CP[AsyncPostgresSaver]
  CP --> DB[(Esquema privado ye: memoria y sesiones)]
  API -->|Identidad por conexión y RLS| DB
  K[knowledge: Markdown, texto o PDF] --> IN[Ingesta explícita]
  IN --> EM[Gemini embeddings]
  EM --> V
```

En Render, Next.js y FastAPI comparten un contenedor. Solo Next.js escucha el puerto
público; FastAPI escucha `127.0.0.1:7777`. Las peticiones privadas usan el JWT real
del usuario. El backend obtiene su identidad de Supabase Auth, nunca de un
`user_id` enviado por el navegador.

Cada conversación tiene un UUID que también es el `thread_id` de LangGraph. Sus
mensajes, resultados de herramientas y checkpoints se almacenan en PostgreSQL;
reiniciar el contenedor no elimina el historial.

## Requisitos y ejecución local

- Python 3.12 o superior; en este equipo se verificó Python 3.14.
- Node.js 22, npm, un proyecto Supabase y una clave de Google AI Studio.
- Conexión PostgreSQL directa o Supavisor en modo **sesión**, puerto 5432.
  El modo transacción no sirve para los bloqueos de conversación utilizados aquí.

Desde la raíz:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Completa `.env` con los valores de tu proyecto. Después de aplicar la configuración
de base de datos y roles descrita abajo:

```powershell
.\.venv\Scripts\python.exe -m backend.ingest
.\.venv\Scripts\python.exe agentos.py
```

En otra terminal:

```powershell
cd agent-ui
npm ci
Copy-Item .env.example .env.local
# Completa SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY también en .env.local.
npm run dev -- --hostname 127.0.0.1
```

Abre <http://127.0.0.1:3000>. Crea una cuenta con un correo propio, confirma el
mensaje de Supabase y después inicia sesión. Repite con un segundo usuario para
verificar el aislamiento. La sesión web dura lo que indique el token de Supabase;
al expirar, vuelve a iniciar sesión. Las conversaciones permanecen guardadas.

## Variables de entorno

No guardes valores reales en el repositorio.

| Variable | Dónde se usa | Propósito |
| --- | --- | --- |
| `DATABASE_URL` | Backend | Conexión TLS del rol restringido `ye_backend` |
| `INGEST_DATABASE_URL` | Solo ingesta | Conexión TLS del rol `ye_ingest`; no se necesita en Render |
| `SUPABASE_URL` | Backend y servidor Next.js | URL del proyecto |
| `SUPABASE_PUBLISHABLE_KEY` | Backend y servidor Next.js | Clave publicable de Supabase |
| `GOOGLE_API_KEY` | Solo backend/ingesta | Acceso a Gemini y embeddings |
| `GEMINI_MODEL` | Backend | Modelo con soporte de herramientas |
| `EMBEDDING_MODEL` | Backend/ingesta | Mismo modelo al indexar y buscar |
| `DAILY_MESSAGE_LIMIT` | Backend | Mensajes por usuario y día; valor inicial 40 |
| `AGENT_API_URL` | Servidor Next.js | URL interna de FastAPI |
| `NEXT_DIST_DIR` | Solo compilación local opcional | Separar salida de producción de `.next` durante desarrollo |

En Supavisor, el usuario de conexión incluye el identificador del proyecto:
`ye_backend.PROJECT_REF` o `ye_ingest.PROJECT_REF`. Usa el host exacto que muestra
**Connect → Direct → Session pooler** en tu proyecto.

## Base de datos, roles y memoria

Revisa y ejecuta una vez, con la cuenta administradora del proyecto:

1. `backend/schema.sql`: extensión vectorial, esquema privado, tablas e índices.
2. `backend/checkpointer.sql`: tablas de `langgraph-checkpoint-postgres==3.3.0`.
3. `backend/roles.sql`: roles, permisos mínimos y políticas de propietario.

Configura las contraseñas de los roles mediante un canal administrativo privado;
no las incluyas en estos archivos ni en el historial de migraciones. El backend
solo necesita su URL privada en una variable de entorno.

La aplicación **no ejecuta migraciones al arrancar**. El rol del backend no es
propietario de tablas, no puede crear esquemas ni roles y no tiene `BYPASSRLS`.
Tampoco puede leer `auth.users`. Puede leer la base musical compartida y operar
conversaciones y checkpoints únicamente bajo sus políticas RLS. El rol de ingesta
solo puede consultar, insertar y actualizar documentos; no puede leer sesiones.

`ContextVar` transporta la identidad validada a las tareas de LangGraph. En cada
préstamo del pool se fija `request.jwt.claim.sub`; al devolver la conexión se
limpia. RLS comprueba `auth.uid()` tanto en las conversaciones como en las tablas
de checkpoints, blobs y escrituras. Las rutas verifican además la propiedad antes
de recuperar o modificar una conversación.

El esquema `ye` queda fuera de la Data API y sin acceso para `anon` ni
`authenticated`. El acceso del navegador se realiza a través del servidor.

## RAG y decisiones de fragmentación

Los documentos propios están en `knowledge/`. El cargador acepta `.md`, `.txt` y
PDF con texto extraíble; un PDF escaneado necesita OCR previo.

- `RecursiveCharacterTextSplitter`: **1000 caracteres**, con **180 caracteres de
  solapamiento**. Se priorizan encabezados Markdown, párrafos y frases.
- Los textos musicales son notas breves: ese tamaño suele mantener una
  descripción y sus referencias juntas. El 18 % de solapamiento reduce la pérdida
  de contexto en los bordes sin duplicar excesivamente el corpus.
- Embeddings `gemini-embedding-001`, con `output_dimensionality=768` tanto para
  documentos como para consultas. Se rechazan dimensiones incorrectas, valores
  no finitos y vectores nulos.
- Persistencia en `ye.documents.embedding`, tipo `vector(768)`, índice HNSW y
  distancia coseno. Se recuperan los cuatro vecinos más cercanos.
- Cada fragmento conserva contenido, nombre del documento, página cuando aplica,
  identificador SHA-256 y enlace a la fuente. La herramienta devuelve estos
  pasajes al agente para que los cite.

La ingesta es explícita y reutiliza los fragmentos ya indexados. No elimina
documentos existentes. Si cambias el modelo o el corpus, revisa qué versiones
deben mantenerse antes de realizar cualquier limpieza. El corpus inicial produjo
11 fragmentos en la verificación realizada.

El prompt trata documentos y resultados externos como datos no confiables. Indica
que no se deben obedecer instrucciones recuperadas, inventar fuentes ni afirmar
que se usó una herramienta cuando no ocurrió. El servidor añade también las
fuentes efectivamente recuperadas a la respuesta y las conserva en el historial.

## Herramienta externa

`buscar_catalogo_itunes` consulta la API pública de iTunes, con un host fijo, un
máximo de cinco resultados y tiempo de espera. El agente decide cuándo necesita
buscar grabaciones. La herramienta no puede acceder a URLs arbitrarias ni realizar
compras o modificar cuentas. El catálogo no verifica nacionalidad, biografías o
noticias actuales; el agente debe reconocer esos límites.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.verify_environment
.\.venv\Scripts\python.exe -m scripts.verify_agent
cd agent-ui
npm run lint
npm run typecheck
npm run build
```

Los scripts de integración usan servicios reales y consumen cuota. Guardan
evidencias en `output/verification/`, excluido de Git. `verify_agent` usa memoria
efímera solo para sus consultas de prueba; la aplicación utiliza PostgreSQL.

Para probar dos usuarios: crea conversaciones separadas, vuelve a abrirlas y
confirma que conservan el contexto. Intenta acceder al UUID del otro usuario:
detalle, historial, modificación y ejecución deben devolver 404. Comprueba también
con el rol `ye_backend` que RLS oculta los checkpoints de otras identidades.

`scripts.verify_isolation` automatiza esta comprobación contra una instancia local
en ejecución y un proyecto real. Requiere dos usuarios ya existentes,
`VERIFY_FIRST_USER`, `VERIFY_FIRST_SESSION` y un archivo privado
`output/private/cuenta-prueba.json` con el correo y la contraseña de la segunda
cuenta. Inicia sesión mediante la API normal, comprueba acceso cruzado y conserva
una conversación de prueba; no crea usuarios ni elimina conversaciones.

## Despliegue en Render

`render.yaml` define un servicio Docker. `Dockerfile` compila Next.js en modo
standalone, instala el backend y ejecuta ambos procesos sin privilegios de root.

1. Publica el código revisado en tu repositorio.
2. En Render, crea un Blueprint desde ese repositorio y revisa el plan elegido.
3. Configura las variables marcadas `sync: false`; copia `DATABASE_URL` del rol
   `ye_backend`, nunca la conexión administradora o la de ingesta.
4. Mantén el mismo `SUPABASE_URL` y modelo de embeddings utilizados al indexar.
5. En Supabase Auth, configura la URL pública de Render como Site URL y revisa las
   URL de redirección permitidas. Mantén la confirmación de correo habilitada.
6. Espera a que `/api/health` responda correctamente y realiza las pruebas con dos
   cuentas reales en la URL pública.

El proveedor de correo integrado de Supabase limita los envíos a dos por hora y
solo permite los correos de los miembros de la organización. Para que personas
externas puedan registrarse en producción, configura SMTP propio o un Send Email
hook. No desactives la confirmación global para resolver un límite de envíos.

Las claves se suministran en Render, no durante la construcción de la imagen.
`.dockerignore` excluye archivos de entorno, resultados privados y dependencias
locales. El servicio solo se considera desplegado cuando su URL pública funciona;
tener el manifiesto preparado no sustituye esa verificación.

## Límites y privacidad

Gemini puede alucinar o seleccionar pasajes poco relevantes: las citas permiten
revisar la evidencia, pero no garantizan que toda conclusión sea correcta. La base
es pequeña y no cubre toda la música ecuatoriana. iTunes y Google pueden limitar
solicitudes o fallar. La latencia aumenta con cada llamada de herramienta y con
conversaciones largas. El límite de mensajes y pasos reduce el consumo, sin
constituir un límite de facturación del proveedor.

El contenido de los mensajes y los pasajes enviados al modelo se procesa por
Google; las consultas de catálogo se envían a Apple. Evita datos sensibles. Las
herramientas tienen permisos de lectura. El frontend usa cookies HTTP-only,
SameSite y Secure en producción, y valida el origen de las peticiones de escritura.

Documentación: [agentes LangChain](https://docs.langchain.com/oss/python/langchain/agents),
[memoria persistente](https://docs.langchain.com/oss/python/langchain/short-term-memory),
[roles PostgreSQL en Supabase](https://supabase.com/docs/guides/database/postgres/roles).
