#!/bin/bash
# ============================================================
# FINMESH - PostgreSQL Healthcheck
# Usage: bash platform/infrastructure/healthcheck.sh
# ============================================================

HOST=${DBT_HOST:-localhost}
PORT=${DBT_PORT:-5433}
USER=${DBT_USER:-datamesh}
DB=${DBT_DBNAME:-finmesh}

echo "Checking PostgreSQL connection..."

if docker exec finmesh_postgres pg_isready -h "$HOST" -p 5432 -U "$USER" -d "$DB" > /dev/null 2>&1; then
    echo "[OK] PostgreSQL is up and accepting connections"
    echo "     Host: $HOST:$PORT | DB: $DB | User: $USER"
    exit 0
else
    echo "[FAIL] PostgreSQL is not reachable"
    echo "       Run 'make up' to start the container"
    exit 1
fi
