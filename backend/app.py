import asyncio
import json
import logging
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import httpx
from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from pydantic import BaseModel, Field

from backend.agent import build_agent
from backend.config import Settings
from backend.db import database_user, conversation_lock, initialize, make_pool, own_session, reserve_message

log = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app):
    settings = Settings.load()
    pool = make_pool(settings.database_url)
    await pool.open(wait=True)
    try:
        await initialize(pool)
        saver = AsyncPostgresSaver(pool)
        # Schema provisioning is an explicit administrator step. The runtime role
        # cannot create/alter tables, bypass RLS, or run saver.setup().
        app.state.pool = pool
        app.state.settings = settings
        app.state.agent = build_agent(settings, pool, saver)
        app.state.saver = saver
        app.state.slots = asyncio.Semaphore(3)
        async with httpx.AsyncClient(timeout=12) as client:
            app.state.http = client
            yield
    finally:
        await pool.close()


app = FastAPI(title="Ye · LangChain musical", lifespan=lifespan, docs_url=None, redoc_url=None)


async def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not credentials:
        raise HTTPException(401, "Inicia sesión para continuar.")
    settings = request.app.state.settings
    try:
        response = await request.app.state.http.get(
            settings.supabase_url.rstrip("/") + "/auth/v1/user",
            headers={"apikey": settings.supabase_key, "Authorization": "Bearer " + credentials.credentials},
        )
    except httpx.HTTPError:
        raise HTTPException(503, "No se pudo validar la sesión.") from None
    if response.status_code != 200:
        raise HTTPException(401, "Tu sesión expiró. Vuelve a iniciar sesión.")
    try:
        user_id = UUID(response.json()["id"])
    except (KeyError, ValueError):
        raise HTTPException(401, "Sesión no válida.") from None
    identity = database_user.set(str(user_id))
    try:
        yield user_id
    finally:
        database_user.reset(identity)


def config(session_id):
    return {"configurable": {"thread_id": str(session_id)}, "recursion_limit": 12}


def content_text(content):
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")


def sources_from_tool(message):
    try:
        data = json.loads(content_text(message.content))
        passages = data.get("passages", [])
        return [
            (f"{p['document_path']} · {p['id'][:8]}", p["source"]) for p in passages
        ] + [(f"iTunes · resultado {i+1}", r["source"]) for i, r in enumerate(data.get("results", []))
             if isinstance(r.get("source"), str) and r["source"].startswith("https://")]
    except (ValueError, TypeError, KeyError):
        return []


def sse(event, **data):
    return "data: " + json.dumps({"event": event, **data}, ensure_ascii=False) + "\n\n"


class SessionBody(BaseModel):
    session_name: str = Field(default="Nueva conversación", min_length=1, max_length=80)


@app.get("/health")
async def health(request: Request):
    async with request.app.state.pool.connection() as conn:
        row = await (await conn.execute("SELECT count(*) AS chunks FROM ye.documents")).fetchone()
    return {"status": "ok", "knowledge_chunks": row["chunks"]}


@app.get("/agents")
async def agents(user=Depends(current_user)):
    return [{"agent_id": "ye", "name": "Ye", "framework": "LangChain"}]


@app.get("/sessions")
async def list_sessions(request: Request, user=Depends(current_user)):
    async with request.app.state.pool.connection() as conn:
        return await (await conn.execute(
            "SELECT * FROM ye.conversations WHERE user_id=%s ORDER BY updated_at DESC LIMIT 200", (user,)
        )).fetchall()


@app.post("/sessions", status_code=201)
async def create_session(body: SessionBody, request: Request, user=Depends(current_user)):
    async with request.app.state.pool.connection() as conn:
        return await (await conn.execute(
            "INSERT INTO ye.conversations(session_id,user_id,session_name) VALUES (%s,%s,%s) RETURNING *",
            (uuid4(), user, body.session_name.strip() or "Nueva conversación"),
        )).fetchone()


@app.get("/sessions/{session_id}")
async def get_session(session_id: UUID, request: Request, user=Depends(current_user)):
    return await own_session(request.app.state.pool, session_id, user)


@app.patch("/sessions/{session_id}")
async def rename_session(session_id: UUID, body: SessionBody, request: Request, user=Depends(current_user)):
    async with request.app.state.pool.connection() as conn:
        row = await (await conn.execute(
            "UPDATE ye.conversations SET session_name=%s, updated_at=now() WHERE session_id=%s AND user_id=%s RETURNING *",
            (body.session_name.strip() or "Nueva conversación", session_id, user),
        )).fetchone()
    if row is None:
        raise HTTPException(404, "Conversación no encontrada.")
    return row


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: UUID, request: Request, user=Depends(current_user)):
    state = request.app.state
    async with conversation_lock(state.pool, session_id) as conn:
        await own_session(state.pool, session_id, user)
        await state.saver.adelete_thread(str(session_id))
        await conn.execute("DELETE FROM ye.conversations WHERE session_id=%s AND user_id=%s", (session_id, user))
    return {"ok": True}


@app.get("/sessions/{session_id}/runs")
async def history(session_id: UUID, request: Request, user=Depends(current_user)):
    state = request.app.state
    await own_session(state.pool, session_id, user)
    snapshot = await state.agent.aget_state(config(session_id))
    runs = []
    for message in snapshot.values.get("messages", []):
        if isinstance(message, HumanMessage):
            runs.append({"run_input": content_text(message.content), "content": ""})
        elif isinstance(message, AIMessage) and not message.tool_calls and runs:
            runs[-1]["content"] = content_text(message.content)
    return runs


@app.post("/agents/ye/runs")
async def run_agent(
    request: Request, session_id: UUID = Form(...), message: str = Form(..., min_length=1, max_length=6000),
    user=Depends(current_user),
):
    state = request.app.state
    await own_session(state.pool, session_id, user)
    if not message.strip():
        raise HTTPException(400, "Escribe un mensaje.")
    await reserve_message(state.pool, user, state.settings.daily_limit)

    async def stream():
        try:
            async with state.slots, conversation_lock(state.pool, session_id):
                await own_session(state.pool, session_id, user)
                snapshot = await state.agent.aget_state(config(session_id))
                if len(snapshot.values.get("messages", [])) >= 160:
                    yield sse("RunError", content="Esta conversación alcanzó su límite. Crea una nueva.")
                    return
                yield sse("RunStarted")
                sources = []
                final = None
                async with asyncio.timeout(120):
                    async for update in state.agent.astream(
                        {"messages": [{"role": "user", "content": message.strip()}]},
                        config=config(session_id), stream_mode="updates",
                    ):
                        for node in update.values():
                            if not isinstance(node, dict):
                                continue
                            for item in node.get("messages", []):
                                if isinstance(item, AIMessage):
                                    for call in item.tool_calls:
                                        yield sse("ToolCallStarted", tool={"tool_name": call["name"]})
                                    if not item.tool_calls:
                                        final = item
                                elif isinstance(item, ToolMessage):
                                    sources.extend(sources_from_tool(item))
                                    yield sse("ToolCallCompleted", tool={"tool_name": item.name})
                if final is None or not content_text(final.content):
                    raise RuntimeError("Respuesta vacía")
                answer = content_text(final.content)
                if sources:
                    unique = list(dict.fromkeys(sources))
                    answer += "\n\n**Fuentes consultadas**\n" + "\n".join(f"- [{label}]({url})" for label, url in unique)
                    await state.agent.aupdate_state(config(session_id), {"messages": [final.model_copy(update={"content": answer})]})
                async with state.pool.connection() as conn:
                    await conn.execute("UPDATE ye.conversations SET updated_at=now() WHERE session_id=%s AND user_id=%s", (session_id, user))
                yield sse("RunContent", content=answer)
                yield sse("RunCompleted")
        except HTTPException as exc:
            yield sse("RunError", content=str(exc.detail))
        except Exception as exc:
            # Exception text can contain provider credentials or private input; do not log it.
            log.warning("Agent execution failed: %s", type(exc).__name__)
            yield sse("RunError", content="No pude completar la respuesta. Revisa la conexión o la cuota del proveedor e inténtalo de nuevo.")

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})
