"""
Shared async database connection helper using asyncpg.

Uses the same DATABASE_URL as the LangGraph AsyncPostgresSaver checkpointer
so both layers share the same Aurora / local Postgres cluster under one driver.
"""

from __future__ import annotations

import logging
from pathlib import Path

import asyncpg

from src.config import config

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


async def run_migrations() -> None:
    """Run all .sql migration files in order. Each uses IF NOT EXISTS so is idempotent."""
    database_url = config.database_url
    if not database_url:
        logger.warning("DATABASE_URL not set — skipping self-evolving migrations")
        return

    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not sql_files:
        return

    conn = await asyncpg.connect(database_url)
    try:
        for sql_file in sql_files:
            logger.info("Running migration: %s", sql_file.name)
            sql = sql_file.read_text(encoding="utf-8")
            await conn.execute(sql)
    finally:
        await conn.close()
    logger.info("Self-evolving migrations complete (%d files)", len(sql_files))


async def execute_query(query: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT query and return rows as dicts."""
    database_url = config.database_url
    if not database_url:
        return []
    conn = await asyncpg.connect(database_url)
    try:
        rows = await conn.fetch(query, *params)
        return [dict(r) for r in rows]
    finally:
        await conn.close()


async def execute_insert(query: str, params: tuple = ()) -> None:
    """Run an INSERT/UPDATE/DELETE query."""
    database_url = config.database_url
    if not database_url:
        logger.warning("DATABASE_URL not set — skipping write operation")
        return
    conn = await asyncpg.connect(database_url)
    try:
        await conn.execute(query, *params)
    finally:
        await conn.close()
