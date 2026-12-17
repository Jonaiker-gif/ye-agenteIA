"""Real RAG and external-tool smoke tests; ephemeral memory only for these probes."""
import asyncio
import json
import selectors
import sys
from pathlib import Path

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from backend.agent import build_agent
from backend.app import content_text
from backend.config import Settings
from backend.db import make_pool


async def main():
    settings = Settings.load()
    pool = make_pool(settings.database_url)
    await pool.open(wait=True)
    evidence = []
    try:
        agent = build_agent(settings, pool, InMemorySaver())
        for name, prompt, expected in [
            ("rag", "Consulta la base propia: ¿quién interpreta Nuestro juramento? Cita el documento recuperado.", "buscar_conocimiento"),
            ("external_tool", "Busca tres grabaciones de Julio Jaramillo en el catálogo de iTunes y enlázalas.", "buscar_catalogo_itunes"),
        ]:
            result = await agent.ainvoke({"messages": [{"role": "user", "content": prompt}]},
                config={"configurable": {"thread_id": "smoke-" + name}, "recursion_limit": 12})
            outputs = [{"name": m.name, "content": content_text(m.content)}
                       for m in result["messages"] if isinstance(m, ToolMessage)]
            assert expected in [o["name"] for o in outputs]
            expected_outputs = [json.loads(o["content"]) for o in outputs if o["name"] == expected]
            key = "passages" if name == "rag" else "results"
            assert any(o.get(key) for o in expected_outputs), f"{name}: herramienta sin resultados"
            answer = next(content_text(m.content) for m in reversed(result["messages"]) if isinstance(m, AIMessage))
            assert "https://" in answer, f"{name}: faltan fuentes"
            evidence.append({"test": name, "tools": [o["name"] for o in outputs], "answer": answer})
            print(name + ": OK (herramienta ejecutada, resultados y fuentes presentes)")
    finally:
        await pool.close()
        path = Path("output/verification/agent.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    try:
        if sys.platform == "win32":
            asyncio.run(main(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
        else:
            asyncio.run(main())
    except Exception as exc:
        from dotenv import dotenv_values
        message = str(exc)
        for value in dotenv_values(".env").values():
            if value and len(value) >= 8:
                message = message.replace(value, "[REDACTED]")
        print(type(exc).__name__ + ": " + message[:1000], file=sys.stderr)
        sys.exit(1)
