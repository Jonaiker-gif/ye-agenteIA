"""Live login for the authorized demo account and real PostgreSQL isolation checks.

Requires an existing first account/session and output/private/cuenta-prueba.json.
No account is created here and existing conversations are never deleted.
"""
import asyncio
import json
import os
import selectors
import sys
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from langgraph.checkpoint.base import empty_checkpoint
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.errors import InsufficientPrivilege

from backend.config import Settings
from backend.db import database_user, make_pool


def events(response):
    response.raise_for_status()
    result = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert any(e["event"] == "RunCompleted" for e in result), "El agente no completó la respuesta."
    assert not any(e["event"] == "RunError" for e in result)
    return "".join(e.get("content", "") for e in result if e["event"] == "RunContent")


async def verify_database(settings, first_user, first_session, second_user, second_session):
    pool = make_pool(settings.database_url)
    await pool.open(wait=True)
    saver = AsyncPostgresSaver(pool)
    checks = []
    try:
        for user, own, foreign in [(first_user, first_session, second_session),
                                   (second_user, second_session, first_session)]:
            token = database_user.set(user)
            try:
                async with pool.connection() as conn:
                    rows = await (await conn.execute("SELECT session_id,user_id FROM ye.conversations")).fetchall()
                    assert rows and all(str(r["user_id"]) == user for r in rows)
                    assert str(own) in [str(r["session_id"]) for r in rows]
                    changed = await conn.execute(
                        "UPDATE ye.conversations SET session_name=session_name WHERE session_id=%s", (UUID(foreign),))
                    assert changed.rowcount == 0
                    try:
                        await conn.execute(
                            "INSERT INTO ye.conversations(session_id,user_id,session_name) VALUES(%s,%s,%s)",
                            (uuid4(), UUID(second_user if user == first_user else first_user), "Intento rechazado por RLS"))
                    except InsufficientPrivilege:
                        pass
                    else:
                        raise AssertionError("RLS permitió insertar para otro usuario.")
                own_checkpoint = await saver.aget_tuple({"configurable": {"thread_id": own, "checkpoint_ns": ""}})
                assert own_checkpoint is not None
                foreign_config = {"configurable": {"thread_id": foreign, "checkpoint_ns": ""}}
                assert await saver.aget_tuple(foreign_config) is None
                try:
                    await saver.aput(foreign_config, empty_checkpoint(), {}, {})
                except InsufficientPrivilege:
                    pass
                else:
                    raise AssertionError("RLS permitió escribir memoria ajena.")
                checks.append("usuario_1" if user == first_user else "usuario_2")
            finally:
                database_user.reset(token)
        async with pool.connection() as conn:
            row = await (await conn.execute("SELECT count(*) AS visible FROM ye.conversations")).fetchone()
            assert row["visible"] == 0, "Una conexión sin identidad heredó acceso."
    finally:
        await pool.close()
    return {"both_users_isolated": checks, "foreign_checkpoint_reads_hidden": True,
            "foreign_checkpoint_writes_denied": True, "identity_cleared_between_checkouts": True,
            "persisted_checkpoints_read_from_new_pool": True}


async def main():
    settings = Settings.load()
    first_user = os.environ["VERIFY_FIRST_USER"]
    first_session = os.environ["VERIFY_FIRST_SESSION"]
    private_path = Path("output/private/cuenta-prueba.json")
    account = json.loads(private_path.read_text(encoding="utf-8"))
    report = {}
    app_url = os.getenv("VERIFY_APP_URL", "http://127.0.0.1:3000").rstrip("/")
    async with httpx.AsyncClient(base_url=app_url, timeout=180) as client:
        login = await client.post("/api/auth/login", json={"username": account["email"], "password": account["password"]})
        assert login.status_code == 200, f"Inicio de sesión HTTP {login.status_code}"
        assert client.cookies.get("ye_access_token"), "Falta la cookie HTTP-only."
        token = client.cookies.get("ye_access_token")
        async with httpx.AsyncClient(timeout=15) as auth:
            profile = await auth.get(settings.supabase_url + "/auth/v1/user",
                headers={"apikey": settings.supabase_key, "Authorization": "Bearer " + token})
            profile.raise_for_status()
            second_user = profile.json()["id"]
        account["id"] = second_user
        private_path.write_text(json.dumps(account, indent=2, ensure_ascii=False), encoding="utf-8")
        listed = await client.get("/api/sessions")
        listed.raise_for_status()
        rows = listed.json()
        assert all(r["user_id"] == second_user for r in rows)
        checks = {}
        for method, path, kwargs in [
            ("GET", f"/api/sessions/{first_session}/runs", {}),
            ("PATCH", f"/api/sessions/{first_session}", {"json": {"sessionName": "No debe cambiar"}}),
            ("POST", "/api/agents/ye/runs", {"json": {"sessionId": first_session, "message": "No debe ejecutarse"}}),
        ]:
            response = await client.request(method, path, **kwargs)
            assert response.status_code == 404, f"Acceso ajeno: {method} devolvió {response.status_code}"
            checks[method + " " + path.replace(first_session, "OTRA_CONVERSACION")] = response.status_code
        session_path = Path("output/verification/demo-session.json")
        if session_path.exists():
            second_session = json.loads(session_path.read_text(encoding="utf-8"))["session_id"]
        else:
            created = await client.post("/api/sessions", json={"sessionName": "Prueba de memoria y aislamiento"})
            created.raise_for_status()
            second_session = created.json()["session_id"]
            session_path.parent.mkdir(parents=True, exist_ok=True)
            session_path.write_text(json.dumps({"session_id": second_session}), encoding="utf-8")
        events(await client.post("/api/agents/ye/runs", json={"sessionId": second_session,
            "message": "Recuerda que prefiero música instrumental. Responde brevemente confirmando mi preferencia."}))
        history = await client.get(f"/api/sessions/{second_session}/runs")
        history.raise_for_status()
        assert any("instrumental" in r["run_input"].lower() for r in history.json())
        answer = events(await client.post("/api/agents/ye/runs", json={"sessionId": second_session,
            "message": "¿Qué tipo de música te dije que prefiero?"}))
        assert "instrumental" in answer.lower(), "No recordó la preferencia guardada."
        report["api"] = {"login": 200, "foreign_access": checks, "history_reopened": True,
                         "continuation_remembers_preference": True}
    report["postgres_rls"] = await verify_database(settings, first_user, first_session, second_user, second_session)
    report["application_url"] = app_url
    path = Path("output/verification/production.json" if app_url.startswith("https://") else "output/verification/isolation.json")
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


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
        print(type(exc).__name__ + ": " + message[:700], file=sys.stderr)
        sys.exit(1)
