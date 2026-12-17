import json

import httpx
import pytest
from langchain_core.messages import ToolMessage

from backend.app import app, sources_from_tool
from backend.rag import DIMENSIONS, load_chunks, vector_literal


def test_corpus_has_stable_bounded_chunks_and_sources():
    chunks = load_chunks()
    assert chunks and chunks == load_chunks()
    assert len({c["id"] for c in chunks}) == len(chunks)
    assert all(0 < len(c["content"]) <= 1000 for c in chunks)
    assert all(c["source"].startswith("https://github.com/Jonaiker-gif/ye-agenteIA/") for c in chunks)


@pytest.mark.parametrize("vector", [[1.0] * 767, [1.0] * 769, [0.0] * DIMENSIONS,
    [float("nan")] * DIMENSIONS, [float("inf")] * DIMENSIONS, [True] * DIMENSIONS])
def test_reject_invalid_embeddings(vector):
    with pytest.raises(ValueError):
        vector_literal(vector)


def test_sources_are_only_from_successful_tool_results():
    error = ToolMessage(content=json.dumps({"error": "Provider unavailable"}), tool_call_id="one")
    assert sources_from_tool(error) == []
    passage = {"id": "abcdef123456", "document_path": "musica.md", "source": "https://example.org/source"}
    result = ToolMessage(content=json.dumps({"passages": [passage]}), tool_call_id="two")
    assert sources_from_tool(result) == [("musica.md · abcdef12", "https://example.org/source")]


@pytest.mark.asyncio
async def test_private_endpoints_reject_anonymous_requests():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for method, path, kwargs in [
            ("GET", "/agents", {}), ("GET", "/sessions", {}),
            ("POST", "/sessions", {"json": {"session_name": "test"}}),
            ("GET", "/sessions/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa/runs", {}),
            ("POST", "/agents/ye/runs", {"data": {"session_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "message": "hello"}}),
        ]:
            response = await client.request(method, path, **kwargs)
            assert response.status_code == 401
