"""
Shared pytest fixtures.

e2e_preflight — session-scoped, opt-in (not autouse).
Apply with @pytest.mark.usefixtures("e2e_preflight") on any test or class
that requires a live stack (Playwright browser tests, integration tests).

Unit tests in test_agent_graph.py and test_e2e_pipeline.py do NOT use this
fixture — they mock all external calls.
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture(scope="session")
def e2e_preflight():
    """Skip the requesting test if any required service is unreachable.

    Checks (in order):
    1. FastAPI backend  — GET http://localhost:8123/health
    2. PostgreSQL       — asyncpg connect + SELECT 1 (only when DATABASE_URL set)
    3. PDF MCP          — GET http://localhost:5001/health  (skipped when USE_INLINE_PDF=true)
    4. Excel MCP        — GET http://localhost:8017/health

    On any failure, pytest.skip() is called with a message naming the failing
    service so the reason is obvious in the output.
    """
    import httpx

    failures: list[str] = []

    # 1. FastAPI health
    try:
        r = httpx.get("http://localhost:8123/health", timeout=3)
        r.raise_for_status()
    except Exception as exc:
        failures.append(f"FastAPI backend (:8123/health): {exc}")

    # 2. PostgreSQL (optional — app works without it via MemorySaver)
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        try:
            import asyncio
            import asyncpg

            async def _check_pg():
                conn = await asyncpg.connect(database_url, timeout=3)
                await conn.fetchval("SELECT 1")
                await conn.close()

            asyncio.get_event_loop().run_until_complete(_check_pg())
        except Exception as exc:
            failures.append(f"PostgreSQL: {exc}")

    # 3. PDF MCP (skip check when USE_INLINE_PDF is set)
    if not os.environ.get("USE_INLINE_PDF"):
        try:
            r = httpx.get("http://localhost:5001/health", timeout=3)
            r.raise_for_status()
        except Exception as exc:
            failures.append(f"PDF MCP (:5001/health): {exc}")

    # 4. Excel MCP
    try:
        r = httpx.get("http://localhost:8017/health", timeout=3)
        r.raise_for_status()
    except Exception as exc:
        failures.append(f"Excel MCP (:8017/health): {exc}")

    if failures:
        pytest.skip(
            "E2E preflight failed — one or more services unreachable:\n"
            + "\n".join(f"  • {f}" for f in failures)
        )
