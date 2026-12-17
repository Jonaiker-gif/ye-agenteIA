from contextlib import asynccontextmanager
from contextvars import ContextVar

from fastapi import HTTPException
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool


database_user: ContextVar[str] = ContextVar("database_user", default="")


async def bind_identity(conn):
    # Called on EVERY checkout, in the requesting task's context. All queries,
    # including LangGraph's internal writes, are subject to the user's RLS rules.
    await conn.execute("SELECT set_config('request.jwt.claim.sub', %s, false)", (database_user.get(),))


async def clear_identity(conn):
    await conn.execute("SELECT set_config('request.jwt.claim.sub', '', false)")


def make_pool(url: str):
    # Direct connection or Supavisor SESSION mode (5432), not transaction mode.
    return AsyncConnectionPool(
        url, open=False, min_size=1, max_size=8, timeout=15,
        check=bind_identity, reset=clear_identity,
        kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row,
                "options": "-c search_path=ye,public,extensions"},
    )


async def initialize(pool):
    async with pool.connection() as conn:
        row = await (await conn.execute(
            "SELECT to_regclass('ye.conversations') AS conversations, "
            "to_regclass('ye.checkpoints') AS checkpoints"
        )).fetchone()
        if not row["conversations"] or not row["checkpoints"]:
            raise RuntimeError("Aplica las migraciones revisadas antes de iniciar Ye.")


async def own_session(pool, session_id, user_id):
    async with pool.connection() as conn:
        row = await (await conn.execute(
            "SELECT * FROM ye.conversations WHERE session_id=%s AND user_id=%s", (session_id, user_id)
        )).fetchone()
    if row is None:
        raise HTTPException(404, "Conversación no encontrada.")
    return row


@asynccontextmanager
async def conversation_lock(pool, session_id):
    async with pool.connection() as conn:
        row = await (await conn.execute(
            "SELECT pg_try_advisory_lock(hashtextextended(%s, 0)) AS locked", (str(session_id),)
        )).fetchone()
        if not row["locked"]:
            raise HTTPException(409, "Esta conversación tiene una operación en curso.")
        try:
            yield conn
        finally:
            await conn.execute("SELECT pg_advisory_unlock(hashtextextended(%s, 0))", (str(session_id),))


async def reserve_message(pool, user_id, limit):
    async with pool.connection() as conn:
        row = await (await conn.execute(
            """INSERT INTO ye.daily_usage (user_id, day, messages) VALUES (%s, CURRENT_DATE, 1)
            ON CONFLICT (user_id, day) DO UPDATE SET messages=ye.daily_usage.messages+1
            WHERE ye.daily_usage.messages < %s RETURNING messages""", (user_id, limit)
        )).fetchone()
    if row is None:
        raise HTTPException(429, "Alcanzaste el límite diario de mensajes. Inténtalo mañana.")
