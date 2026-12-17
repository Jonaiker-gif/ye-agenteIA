"""Read-only DB checks and real provider embeddings; never prints credentials."""
import asyncio
import json
import sys
import selectors
from pathlib import Path

from backend.config import Settings
from backend.db import make_pool
from backend.rag import DIMENSIONS, embeddings, vector_literal


async def main():
    settings = Settings.load()
    report = {}
    pool = make_pool(settings.database_url)
    await pool.open(wait=True)
    try:
        async with pool.connection() as conn:
            row = await (await conn.execute(
                "SELECT current_user AS role, "
                "(SELECT count(*) FROM ye.conversations) AS anonymous_visible_conversations, "
                "(SELECT count(*) FROM ye.documents) AS knowledge_chunks"
            )).fetchone()
            assert row["role"] == "ye_backend"
            assert row["anonymous_visible_conversations"] == 0
            report["database"] = dict(row)
    finally:
        await pool.close()
    embedder = embeddings(settings)
    query = await embedder.aembed_query("Música ecuatoriana: el pasillo")
    documents = await embedder.aembed_documents([
        "Julio Jaramillo interpreta Nuestro juramento.",
        "Carlota Jaramillo es una referente del pasillo ecuatoriano.",
    ])
    assert len(documents) == 2
    for vector in [query, *documents]:
        vector_literal(vector)
        assert len(vector) == DIMENSIONS
    report["embeddings"] = {
        "model": settings.embedding_model, "query_dimensions": len(query),
        "document_dimensions": [len(v) for v in documents],
    }
    path = Path("output/verification/environment.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        if sys.platform == "win32":
            asyncio.run(main(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
        else:
            asyncio.run(main())
    except Exception as exc:
        # Provider exception messages can include the supplied key or connection URL.
        from dotenv import dotenv_values
        message = str(exc)
        for value in dotenv_values(".env").values():
            if value and len(value) >= 8:
                message = message.replace(value, "[REDACTED]")
        print(type(exc).__name__ + ": " + message[:1000], file=sys.stderr)
        sys.exit(1)
