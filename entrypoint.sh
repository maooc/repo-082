#!/bin/bash
set -e

echo "=== Starting PostgreSQL ==="
docker-entrypoint.sh postgres &

echo "=== Waiting for PostgreSQL to be ready ==="
for i in $(seq 1 60); do
  if pg_isready -h localhost -p 5432 -U dc_user -d data_catalog_db > /dev/null 2>&1; then
    echo "PostgreSQL is ready"
    break
  fi
  if [ "$i" -eq 60 ]; then
    echo "PostgreSQL failed to start within 60 seconds"
    exit 1
  fi
  sleep 1
done

echo "=== Running database migrations ==="
cd /app
PYTHONPATH=/app alembic upgrade head
echo "Database migrations completed"

echo "=== Loading seed data ==="
PYTHONPATH=/app python seed_data.py
echo "Seed data loaded"

echo "=== Starting web server ==="
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
