# Interfaz de Ye

Interfaz propia de Next.js para el agente musical LangChain. Incluye registro,
inicio de sesión con Supabase Auth, chat con fuentes y lista de conversaciones.

Las instrucciones completas de instalación, variables, seguridad y despliegue
están en el [README principal](../README.md).

Configura `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` y `AGENT_API_URL` en
`.env.local`. El archivo no se publica en Git. `GOOGLE_API_KEY` y las conexiones
PostgreSQL se configuran únicamente en el backend.

```powershell
npm ci
npm run dev -- --hostname 127.0.0.1
```
