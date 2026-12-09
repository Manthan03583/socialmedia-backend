#!/bin/sh
set -eu

echo "Running Alembic migrations..."
alembic upgrade head

echo "Starting Gunicorn server..."
exec gunicorn -w "${WEB_CONCURRENCY:-4}" -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000
