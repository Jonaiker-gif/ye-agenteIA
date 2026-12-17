# Verificación de Ye

Pruebas realizadas el 16 de diciembre de 2026 con el proyecto Supabase dedicado
`ye-agenteia`. Este documento no contiene credenciales ni contraseñas.

| Comprobación | Resultado observado |
| --- | --- |
| Migración inicial autorizada | Aplicada; tablas con RLS e índices presentes |
| Roles mínimos | `ye_backend` y `ye_ingest` sin superusuario, creación de roles, creación de bases ni `BYPASSRLS` |
| Propiedad de tablas | Administrador del proyecto; el backend no es propietario |
| Permisos | Backend sin `CREATE` en `ye` y sin lectura de `auth.users`; ingesta sin acceso a conversaciones |
| Embeddings reales | Una consulta y dos documentos generaron 768 dimensiones cada uno |
| Ingesta | Tres documentos musicales, once fragmentos persistidos con `vector(768)` |
| Agente real: RAG | Ejecutó `buscar_conocimiento`, recibió pasajes y respondió con fuente |
| Agente real: catálogo | Ejecutó `buscar_catalogo_itunes` y respondió con enlaces a grabaciones |
| Autenticación | Peticiones anónimas y tokens inválidos rechazados con 401 |
| Cuenta de prueba | Creada mediante el panel oficial con autorización del usuario; inicio de sesión HTTP 200 |
| API de acceso cruzado | Historial, modificación y ejecución sobre conversación ajena devuelven 404 |
| RLS: conversaciones | Ambos usuarios ven solo sus propias sesiones; insertar para otra identidad está bloqueado |
| RLS: memoria | Lecturas de checkpoints ajenos ocultas; escrituras ajenas rechazadas |
| Pool | Una conexión prestada sin identidad no hereda acceso del usuario anterior |
| Persistencia | Checkpoints propios recuperados desde un nuevo pool PostgreSQL |
| Continuación | La segunda cuenta recordó su preferencia por música instrumental al continuar su sesión |
| Pruebas locales | Nueve pruebas pytest aprobadas |
| Interfaz | ESLint y TypeScript aprobados; compilación de producción verificada |
| Secretos | Archivos publicables comprobados contra las claves y contraseñas privadas locales |

Los resultados detallados quedan en `output/verification/`, fuera de Git.
`scripts/verify_environment.py`, `scripts/verify_agent.py` y
`scripts/verify_isolation.py` permiten repetir las pruebas con la configuración
privada del entorno.

Límites encontrados: el correo integrado de Supabase devolvió
`over_email_send_rate_limit`; el segundo usuario de prueba se creó desde el panel
administrativo sin desactivar la confirmación global. Gemini 4 Hydrogen devolvió
503 por alta demanda; Gemini 3.5 Flash-Lite completó las pruebas de herramientas.

Este registro corresponde a la verificación local con servicios cloud. La URL
pública de Render y las capturas de producción se documentarán después del
despliegue efectivo.
