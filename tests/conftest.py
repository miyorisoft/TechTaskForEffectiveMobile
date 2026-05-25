"""Pytest fixtures for the EM Auth tests.

We swap PostgreSQL for SQLite+aiosqlite by setting the `DATABASE_URL`
environment variable *before* importing any application module. The
ORM uses `sqlalchemy.Uuid`, which is database-agnostic, so the same
models / migrations are not needed (we just call `metadata.create_all`).
"""
from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

# IMPORTANT: env overrides must happen before any `app.*` import,
# because `app.core.config.settings = Settings()` is evaluated at import time.
_TEST_DB_FILE = Path(__file__).parent / "_test_em_auth.db"
if _TEST_DB_FILE.exists():
    _TEST_DB_FILE.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_FILE.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-do-not-use-in-prod"
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db.base import AsyncSessionLocal, Base, engine  # noqa: E402
from app.db.seed import seed  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
async def _prepare_database() -> AsyncIterator[None]:
    """Create schema + seed roles/elements/rules once per test session."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed()
    yield
    await engine.dispose()
    if _TEST_DB_FILE.exists():
        _TEST_DB_FILE.unlink(missing_ok=True)


@pytest.fixture(autouse=True)
async def _reset_state_before_test() -> AsyncIterator[None]:
    """Reset DB state before every test:

    - delete users NOT in the seed list (test-created users)
    - re-run `seed()` (idempotent) so:
        * any soft-deleted seed user comes back fresh
        * any mutated access_rule flag is re-synced to the canonical policy
    """
    async with AsyncSessionLocal() as db:
        await db.execute(
            text(
                "DELETE FROM users "
                "WHERE email NOT IN "
                "('admin@test.com', 'manager@test.com', 'user@test.com')"
            )
        )
        await db.commit()
    await seed()
    yield


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTPX async client wired to the FastAPI app via ASGITransport."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
