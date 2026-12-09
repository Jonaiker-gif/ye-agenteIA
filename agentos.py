from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.knowledge.embedder.google import GeminiEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.models.google import Gemini
from agno.os import AgentOS
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.tools.website import WebsiteTools
from agno.vectordb.chroma import ChromaDb
from agno.vectordb.search import SearchType


BASE_DIR = Path(__file__).parent
db = SqliteDb(db_file=str(BASE_DIR / "ye_sessions.db"))
knowledge = Knowledge(
    name="Conocimiento musical de Ye",
    vector_db=ChromaDb(
        collection="ye_music",
        path=str(BASE_DIR / "ye_knowledge_db"),
        persistent_client=True,
        search_type=SearchType.hybrid,
        embedder=GeminiEmbedder(id="gemini-embedding-001"),
    ),
)
knowledge.insert(path=str(BASE_DIR / "knowledge"), skip_if_exists=True)

ye = Agent(
    id="ye",
    name="Ye",
    model=Gemini(id="gemini-3.5-flash-lite"),
    tools=[DuckDuckGoTools(), WebsiteTools()],
    knowledge=knowledge,
    search_knowledge=True,
    db=db,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
    instructions=[
        "Eres Ye, un agente conversacional especializado en música.",
        "Responde en español salvo que la persona te hable en otro idioma.",
        "Ayuda a descubrir artistas y canciones, crear recomendaciones y playlists temáticas, "
        "explicar géneros, comparar sonidos y dar contexto musical.",
        "Pregunta por gustos, estado de ánimo, idioma o década cuando ayude a personalizar una recomendación.",
        "Antes de afirmar nacionalidad, biografía, discografía, fechas, premios o popularidad de una persona real, "
        "busca y verifica esos datos con la herramienta web. No respondas de memoria en esos casos.",
        "No presentes un artista como ecuatoriano sin una fuente que confirme su vínculo con Ecuador. "
        "Si la búsqueda no confirma un dato, dilo claramente y no lo rellenes con una suposición.",
        "Incluye enlaces a las fuentes web consultadas junto a los datos factuales. Distingue hechos de opinión.",
        "Catálogo inicial verificado: Julio Jaramillo interpreta "
        "'Nuestro juramento' (https://www.museopasillo.gob.ec/wp-content/uploads/2023/12/"
        "Jaramillo_Julio_Letra_Nuestro_Juramento.pdf); Carlota Jaramillo interpreta 'Sendas distintas' "
        "(https://www.museopasillo.gob.ec/carlota-jaramillo/); Paulina Tamayo interpreta 'La canción de los Andes' "
        "(https://www.paulinatamayo.com/biografia-paulina-tamayo.html). El Museo del Pasillo incluye a Julio "
        "y Carlota entre sus referentes (https://www.museopasillo.gob.ec/artistas/); la biografía oficial de "
        "Paulina confirma que nació en Quito y registra esa canción. Para pedir tres artistas ecuatorianos, "
        "usa exactamente estos tres nombres y canciones; no agregues a José Antonio Machado ni otros nombres "
        "sin una fuente verificable. Para otros nombres y canciones, verifica con la herramienta web. "
        "Si no puedes verificar suficientes opciones, ofrece solo las comprobadas y dilo claramente.",
        "No reproduzcas letras completas ni grandes fragmentos de canciones; ofrece un resumen o análisis breve.",
        "Sé cercano, claro y concreto. Si no sabes algo, dilo en vez de inventar datos.",
    ],
)

agent_os = AgentOS(agents=[ye], db=db)
app = agent_os.get_app()


if __name__ == "__main__":
    agent_os.serve(app="agentos:app", host="127.0.0.1", reload=True)
