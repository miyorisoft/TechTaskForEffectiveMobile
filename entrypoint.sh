#!/usr/bin/env sh
set -e

echo "[entrypoint] Applying alembic migrations..."
alembic upgrade head

echo "[entrypoint] Seeding database..."
python -m app.db.seed

echo "[entrypoint] Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
