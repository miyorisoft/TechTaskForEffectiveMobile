from __future__ import annotations

from fastapi import FastAPI

from app.routers import admin, auth, mock_resources, users


app = FastAPI(
    title="EM Auth — RBAC Backend",
    description=(
        "FastAPI + PostgreSQL + SQLAlchemy (async) + Alembic. "
        "Manual JWT auth and RBAC via roles / business_elements / access_rules."
    ),
    version="1.0.0",
    openapi_tags=[
        {"name": "auth", "description": "Registration, login, logout"},
        {"name": "users", "description": "Current user profile management"},
        {"name": "admin", "description": "RBAC rules management (admin only)"},
        {"name": "resources", "description": "Mock business resources"},
    ],
)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(admin.router)
app.include_router(mock_resources.router)
