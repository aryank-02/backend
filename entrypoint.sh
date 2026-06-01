#!/bin/sh
# Apply database migrations, then start the API server. Running migrations on
# startup keeps the schema in sync across deploys without a manual step.
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
