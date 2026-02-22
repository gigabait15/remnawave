#!/bin/sh
set -e

echo "Waiting for PostgreSQL at ${DB_HOST:-localhost}:${DB_PORT:-5432}..."
uv run python -c "
import sys
import time
import psycopg2
from src.core.settings.config import settings

for i in range(60):
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            dbname=settings.DB_NAME,
            connect_timeout=2,
        )
        conn.close()
        print('PostgreSQL is ready.')
        sys.exit(0)
    except Exception as e:
        if i == 0:
            print(f'Waiting... ({e})')
        time.sleep(1)
print('Timeout waiting for PostgreSQL.', file=sys.stderr)
sys.exit(1)
"

echo "Running migrations..."
uv run alembic upgrade head

echo "Starting application."
exec "$@"
