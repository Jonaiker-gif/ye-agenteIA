"""Run explicitly: python -m backend.ingest. No embedding costs during server startup."""
import asyncio
import os
import sys
import selectors

from backend.config import Settings
from backend.db import initialize, make_pool
from backend.rag import embeddings, load_chunks, vector_literal


async def main():
    settings = Settings.load()
    ingest_url = os.getenv("INGEST_DATABASE_URL")
    if not ingest_url:
        raise RuntimeError("Configura INGEST_DATABASE_URL con el rol ye_ingest.")
    pool = make_pool(ingest_url)
    await pool.open(wait=True)
    try:
        await initialize(pool)
        chunks = load_chunks()
        if not chunks:
            raise RuntimeError("No hay documentos; no se modificó la base.")
        async with pool.connection() as conn:
            existing = await (await conn.execute(
                "SELECT id FROM ye.documents WHERE embedding_model=%s", (settings.embedding_model,)
            )).fetchall()
        known = {row["id"] for row in existing}
        pending = [c for c in chunks if c["id"] not in known]
        embedder = embeddings(settings)
        for offset in range(0, len(pending), 16):
            batch = pending[offset:offset + 16]
            vectors = await embedder.aembed_documents([c["content"] for c in batch])
            if len(vectors) != len(batch):
                raise RuntimeError("El proveedor no devolvió un vector por fragmento.")
            async with pool.connection() as conn, conn.transaction():
                for chunk, vector in zip(batch, vectors, strict=True):
                    await conn.execute(
                        """INSERT INTO ye.documents
                        (id, document_path, content, source, page, embedding_model, embedding)
                        VALUES (%s,%s,%s,%s,%s,%s,%s::extensions.vector)
                        ON CONFLICT (id) DO UPDATE SET embedding=excluded.embedding,
                        embedding_model=excluded.embedding_model""",
                        (chunk["id"], chunk["document_path"], chunk["content"], chunk["source"],
                         chunk["page"], settings.embedding_model, vector_literal(vector)),
                    )
        # Keep all existing passages. Any future cleanup requires explicit approval.
        print(f"Documentos indexados: {len({c['document_path'] for c in chunks})}; "
              f"fragmentos: {len(chunks)}; embeddings nuevos: {len(pending)}")
    finally:
        await pool.close()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.run(main(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
    else:
        asyncio.run(main())
