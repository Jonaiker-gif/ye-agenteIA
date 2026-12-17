"""Create the practice report from actual production evidence in output/."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/pdf"
LIME = colors.HexColor("#c8f36b")
INK = colors.HexColor("#111820")
MUTED = colors.HexColor("#566373")
URL = "https://ye-agenteia.onrender.com"
REPO = "https://github.com/Jonaiker-gif/ye-agenteIA/tree/codex/langchain-rag-cloud"


def main():
    for name in ("environment", "production"):
        assert (ROOT / f"output/verification/{name}.json").exists(), f"Falta evidencia: {name}"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Body", fontName="Helvetica", fontSize=10, leading=15, textColor=INK, spaceAfter=9))
    styles.add(ParagraphStyle("TitleYe", fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=INK, spaceAfter=18))
    styles.add(ParagraphStyle("SubYe", fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=INK, spaceBefore=10, spaceAfter=8))
    styles.add(ParagraphStyle("CaptionYe", fontName="Helvetica", fontSize=8, leading=11, textColor=MUTED, spaceAfter=12))
    styles.add(ParagraphStyle("CellYe", fontName="Helvetica", fontSize=8.5, leading=11, textColor=INK))
    styles.add(ParagraphStyle("CodeYe", fontName="Courier", fontSize=8, leading=12, textColor=INK, backColor=colors.HexColor("#f1f4ed"), borderPadding=7, spaceAfter=10))
    styles.add(ParagraphStyle("CoverTitle", fontName="Helvetica-Bold", fontSize=40, leading=44, textColor=colors.white, spaceAfter=22))
    styles.add(ParagraphStyle("CoverBody", fontName="Helvetica", fontSize=12, leading=19, textColor=colors.HexColor("#d7dfdf"), spaceAfter=16))
    story = []

    def p(text, style="Body"):
        story.append(Paragraph(text, styles[style]))

    def title(number, text):
        story.append(PageBreak())
        p(f"{number:02d} / {text}", "TitleYe")

    def table(rows, widths=(165, 330)):
        content = [[Paragraph(escape(str(c)), styles["CellYe"]) for c in row] for row in rows]
        t = Table(content, colWidths=widths, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9f3d8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f8fa")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#bdcdb0")),
        ]))
        story.extend([t, Spacer(1, 12)])

    def figure(name, caption, max_height=220):
        path = ROOT / "output/evidence" / name
        assert path.exists(), f"Falta captura real: {name}"
        w, h = ImageReader(str(path)).getSize()
        ratio = min(495 / w, max_height / h)
        story.append(Image(str(path), width=w*ratio, height=h*ratio, hAlign="LEFT"))
        story.append(Spacer(1, 6))
        p(caption, "CaptionYe")

    p("PRÁCTICA #3", "CoverBody")
    story.append(Spacer(1, 22))
    p("YE.<br/>Agente musical<br/>con inteligencia artificial", "CoverTitle")
    p("LangChain · RAG · herramientas · sesiones · usuarios · nube", "CoverBody")
    story.append(Spacer(1, 32))
    p("<b>Universidad Laica Eloy Alfaro de Manabí</b><br/>Pazmiño Bazurto Carlos Jonaiker<br/>Perspectiva de la Inteligencia Artificial", "CoverBody")
    p("Modalidad individual<br/>Unidades 2.4, 3.4 y 4.4<br/>16 de diciembre de 2026", "CoverBody")
    p(f'<link href="{URL}" color="#c8f36b">{URL}</link>', "CoverBody")
    p("Informe de implementación y pruebas reales en producción.<br/>Las credenciales del docente se entregan por separado.", "CoverBody")

    title(1, "Arquitectura y propósito")
    p("Ye ayuda a consultar información musical y encontrar grabaciones. Se migró la implementación previa de Agno y almacenamiento local a un agente creado con <b>LangChain create_agent</b>, con documentos y memoria en PostgreSQL y cuentas de Supabase Auth.")
    d = Drawing(495, 320)

    def box(x, y, w, h, lines, green=False):
        d.add(Rect(x, y, w, h, rx=8, ry=8, fillColor=LIME if green else colors.HexColor("#edf2f5"), strokeColor=colors.HexColor("#b9c5ce")))
        for i, text in enumerate(lines):
            d.add(String(x+w/2, y+h/2+(len(lines)-1)*6-i*12-3, text, textAnchor="middle", fontName="Helvetica-Bold" if i == 0 else "Helvetica", fontSize=9, fillColor=INK))

    def arrow(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=1))
        import math
        a = math.atan2(y2-y1, x2-x1)
        pts = [x2, y2, x2-7*math.cos(a-.45), y2-7*math.sin(a-.45), x2-7*math.cos(a+.45), y2-7*math.sin(a+.45)]
        d.add(Polygon(pts, fillColor=MUTED, strokeColor=MUTED))

    box(175, 270, 145, 38, ["Usuario", "Chat web"], True)
    box(175, 205, 145, 42, ["Next.js", "Interfaz y proxy autenticado"])
    box(0, 205, 140, 42, ["Supabase Auth", "Registro y validación de JWT"])
    box(175, 137, 145, 42, ["FastAPI", "Identidad y propiedad de sesión"])
    box(175, 67, 145, 42, ["LangChain create_agent", "Rol, límites y herramientas"], True)
    box(355, 137, 140, 42, ["Google Gemini", "Modelo generativo"])
    box(0, 0, 145, 51, ["PostgreSQL + pgvector", "Documentos 768 dimensiones", "Sesiones y checkpoints con RLS"])
    box(355, 0, 140, 51, ["iTunes Search API", "Catálogo de grabaciones"])
    arrow(247, 270, 247, 247)
    arrow(247, 205, 247, 179)
    arrow(175, 226, 140, 226)
    arrow(140, 209, 175, 158)
    arrow(247, 137, 247, 109)
    arrow(320, 91, 355, 150)
    arrow(175, 82, 145, 42)
    arrow(320, 82, 355, 42)
    story.extend([d, Spacer(1, 14)])
    p("La ingesta sigue una ruta separada: documentos propios → fragmentos → embeddings → pgvector. El rol de ingesta no puede acceder a conversaciones. En Render, solo Next.js expone el puerto público; FastAPI escucha en la interfaz local del contenedor.")
    p("Cada conversación tiene un UUID utilizado como thread_id. AsyncPostgresSaver conserva el estado del agente, incluidas las llamadas a herramientas, para reabrir y continuar sesiones después de reiniciar procesos.")

    title(2, "De la instalación a la configuración")
    p("<b>1. Preparar el entorno.</b> Se utilizaron Python 3.14 y Node.js 22. Las dependencias de Python quedaron fijadas con hashes para Windows y Linux; el frontend conserva package-lock.json.")
    p("python -m venv .venv<br/>.venv/Scripts/python.exe -m pip install -r requirements.txt<br/>cd agent-ui<br/>npm ci", "CodeYe")
    p("<b>2. Configurar variables.</b> El backend lee .env y el servidor Next.js lee agent-ui/.env.local. Se corrigió un fallo inicial en el registro causado por la ausencia del segundo archivo. Ningún secreto se incluye en Git ni en la imagen Docker.")
    table([["Variable", "Uso"], ["DATABASE_URL", "Rol restringido ye_backend, con TLS"], ["INGEST_DATABASE_URL", "Rol ye_ingest; solo indexación"], ["SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY", "Autenticación en ambos servidores"], ["GOOGLE_API_KEY", "Modelo y embeddings; solo backend/ingesta"], ["GEMINI_MODEL / EMBEDDING_MODEL", "Gemini 3.5 Flash-Lite / gemini-embedding-001"], ["AGENT_API_URL", "Conexión privada de Next.js a FastAPI"]])
    p("<b>3. Aprovisionar la base.</b> Se revisó y autorizó schema.sql antes de aplicarlo al proyecto dedicado ye-agenteia. Luego se crearon las tablas del checkpointer y dos roles de mínimo privilegio mediante los archivos checkpointer.sql y roles.sql.")
    p("<b>4. Indexar e iniciar.</b> Se ejecutó la ingesta explícitamente, seguida del backend y la interfaz. La aplicación no realiza migraciones al arrancar.")
    p(".venv/Scripts/python.exe -m backend.ingest<br/>.venv/Scripts/python.exe agentos.py<br/># En otra terminal, dentro de agent-ui:<br/>npm run dev -- --hostname 127.0.0.1", "CodeYe")
    p("Las instrucciones reproducibles y los nombres completos de las variables están en el README del repositorio. La conexión usa Supavisor en modo sesión, necesario para los bloqueos por conversación.")

    title(3, "RAG con una base vectorial real")
    table([["Decisión", "Implementación y justificación"], ["Corpus", "Tres archivos propios sobre música ecuatoriana, artistas y Kanye West; once fragmentos indexados."], ["Fragmentación", "1000 caracteres y 180 de solapamiento (18 %). Se priorizan encabezados, párrafos y frases para conservar contexto y referencias."], ["Embeddings", "gemini-embedding-001, output_dimensionality=768. Una consulta y dos documentos reales devolvieron 768 componentes cada uno."], ["Persistencia", "ye.documents.embedding es vector(768). Índice HNSW y distancia coseno; se recuperan cuatro pasajes."], ["Fuentes", "Cada pasaje conserva documento, identificador SHA-256, página cuando aplica y enlace. La herramienta devuelve esa evidencia al agente."]])
    figure("produccion-rag.jpg", "Figura 1. Consulta real en producción sobre Nuestro juramento. La respuesta identifica a Julio Jaramillo y presenta los documentos recuperados como fuentes.")
    p("El tamaño elegido es adecuado para las notas musicales breves: reduce cortes entre descripciones y referencias. El solapamiento retiene contexto en los bordes. La ingesta reutiliza fragmentos ya existentes y no elimina datos. El servidor rechaza vectores con tamaño incorrecto, componentes no finitos o todos sus valores en cero.")

    title(4, "Herramienta externa e historial")
    figure("produccion-herramienta.jpg", "Figura 2. Consulta real del catálogo público iTunes: canciones y enlaces de Apple Music. El agente ejecutó buscar_catalogo_itunes; los resultados no fueron una lista fija del frontend.", 212)
    p("La herramienta usa un host fijo, consulta de longitud limitada, un máximo de cinco resultados y tiempo de espera. Solo tiene permisos de lectura. El catálogo permite encontrar grabaciones, pero no demuestra datos biográficos o noticias recientes.")
    figure("produccion-historial.jpg", "Figura 3. Reapertura en la URL pública de una conversación guardada. Ye recuerda la preferencia por música instrumental y permite continuar el intercambio.", 212)
    p("La prueba verificó el historial mediante la API y recuperó checkpoints desde un nuevo pool de PostgreSQL. La persistencia depende de Supabase, por lo que no se pierde cuando Render reinicia el contenedor.")

    title(5, "Usuarios, RLS y seguridad")
    p("Se verificaron dos cuentas distintas. La primera se registró y confirmó mediante el flujo normal. El correo integrado de Supabase alcanzó su límite de envíos; con autorización expresa, la segunda cuenta se creó desde el panel oficial y quedó confirmada individualmente. La confirmación global siguió habilitada.")
    figure("dos-usuarios-detalle.jpg", "Figura 4. Detalle de las dos cuentas reales en Supabase Auth. Las contraseñas y claves privadas se entregan por separado y no aparecen en el informe.", 185)
    table([["Prueba", "Resultado real"], ["Sin sesión / token inválido", "HTTP 401"], ["Otra conversación: historial, cambio y ejecución", "HTTP 404 en las tres rutas"], ["RLS de ambos usuarios", "Solo sus propias conversaciones son visibles"], ["Memoria de otro usuario", "Lectura oculta y escritura rechazada"], ["Conexión reutilizada sin identidad", "Cero conversaciones visibles"], ["Privilegios del backend", "Sin superusuario, BYPASSRLS, CREATE en ye ni lectura de auth.users"]])
    p("El backend valida el JWT con Supabase y establece la identidad por conexión; la limpia al devolverla al pool. RLS relaciona los checkpoints con el propietario de la conversación. El contenido recuperado se trata como dato no confiable, no como instrucciones. Las herramientas no pueden ejecutar código, enviar mensajes o modificar cuentas.")

    title(6, "Despliegue y pruebas de producción")
    p(f'<b>Aplicación:</b> <link href="{URL}" color="#285a20">{URL}</link><br/><b>Repositorio:</b> <link href="{REPO}" color="#285a20">rama codex/langchain-rag-cloud</link>')
    p("El Dockerfile compila Next.js en modo standalone e instala el backend con versiones fijadas. Ambos procesos se ejecutan como usuario sin privilegios. Render publica Next.js y comprueba /api/health; FastAPI permanece en 127.0.0.1:7777.")
    figure("render-publicado.jpg", "Figura 5. Servicio Docker publicado en Render, plan Free. La versión comprobada contiene el commit e459912; el despliegue anterior también había completado sus pruebas.", 195)
    p("<b>Secuencia:</b> publicar la rama revisada; seleccionar el repositorio en Render; elegir Docker y Free; configurar las siete variables autorizadas; usar /api/health; desplegar y verificar la URL. El rol de ingesta y las contraseñas de prueba se excluyeron de las variables del servicio. Supabase Auth quedó configurado para usar la URL pública como Site URL.")
    table([["Verificación", "Resultado"], ["Compilación local", "Next.js, ESLint y TypeScript aprobados"], ["Pruebas automatizadas", "Nueve pruebas pytest aprobadas; GitHub Actions completado con éxito"], ["URL pública", "Login HTTP 200, historial reabierto y preferencia recordada"], ["Acceso cruzado en producción", "Historial, modificación y ejecución ajena: HTTP 404"], ["Secretos", "Archivos publicables comprobados contra las credenciales privadas locales"]])
    p("Para registro público de personas externas debe configurarse SMTP propio o un Send Email hook. El correo integrado está limitado; la cuenta del docente ya permite evaluar el agente desplegado.")

    title(7, "Límites, conclusiones y referencias")
    p("<b>Alucinaciones y cobertura.</b> El corpus es pequeño y no representa toda la música ecuatoriana. RAG mejora la trazabilidad, pero una cita no garantiza que toda conclusión esté respaldada. En una respuesta el modelo añadió la etiqueta 'bolero-pasillo'; el sistema no validó automáticamente esa clasificación contra los pasajes. Se deben revisar las atribuciones y distinguir recomendaciones de hechos.")
    p("<b>Costos y cuotas.</b> Render utiliza el plan gratuito mostrado en el panel. No se calculó un costo monetario exacto de las llamadas a Google. La ingesta, las consultas vectoriales y las respuestas consumen cuota; el límite de cuarenta mensajes diarios por usuario reduce el uso, sin sustituir un límite de facturación del proveedor.")
    p("<b>Latencia y disponibilidad.</b> La primera selección de Gemini devolvió 503 por alta demanda; Gemini 3.5 Flash-Lite completó las pruebas. Cada herramienta añade una llamada de red. El servicio gratuito de Render puede tardar en reactivarse tras inactividad. Un parámetro de muestreo ignorado por el proveedor no garantiza respuestas más consistentes.")
    p("<b>Privacidad.</b> Google procesa los mensajes y pasajes enviados al modelo; Apple recibe las consultas del catálogo. Se informa al usuario que evite datos sensibles. La separación por usuario se comprobó en la API y mediante RLS, y se conservaron las conversaciones existentes.")
    p("<b>Conclusiones.</b> La solución reúne un agente LangChain con rol propio, búsqueda vectorial persistente, una herramienta externa decidida por el agente y memoria por conversación. Las pruebas verificaron respuestas con fuentes, continuidad de sesiones y aislamiento entre cuentas. El despliegue público y las evidencias permiten evaluar el sistema más allá de una ejecución local. Como mejoras futuras se propone ampliar y revisar el corpus, configurar SMTP de producción y medir costos y latencias por ejecución.")
    p("Referencias", "SubYe")
    for label, link in [
        ("LangChain: agentes", "https://docs.langchain.com/oss/python/langchain/agents"),
        ("LangChain: memoria por conversación", "https://docs.langchain.com/oss/python/langchain/short-term-memory"),
        ("Supabase: roles PostgreSQL", "https://supabase.com/docs/guides/database/postgres/roles"),
        ("Supabase: límites de Auth y correo SMTP", "https://supabase.com/docs/guides/auth/auth-smtp"),
        ("Render: configuración de servicios", "https://render.com/docs/blueprint-spec"),
    ]:
        p(f'<link href="{link}" color="#285a20">{escape(label)}</link>', "CaptionYe")

    def page(canvas, doc):
        if doc.page == 1:
            canvas.setFillColor(INK)
            canvas.rect(0, 0, *A4, stroke=0, fill=1)
            canvas.setFillColor(LIME)
            canvas.rect(48, A4[1]-54, 58, 5, stroke=0, fill=1)
        else:
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawString(48, A4[1]-30, "YE / PRÁCTICA #3 / INFORME TÉCNICO")
            canvas.setFont("Helvetica", 8)
            canvas.drawRightString(A4[0]-48, 27, str(doc.page))
            canvas.drawString(48, 27, "Pazmiño Bazurto Carlos Jonaiker")

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "informe-practica-3-ye.pdf"
    doc = SimpleDocTemplate(str(target), pagesize=A4, rightMargin=48, leftMargin=48,
        topMargin=58, bottomMargin=48, title="Práctica #3 - Ye, agente musical",
        author="Pazmiño Bazurto Carlos Jonaiker")
    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(target)


if __name__ == "__main__":
    main()
