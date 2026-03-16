-- ============================================================
-- FINMESH - Database Initialization
-- Run once when setting up the environment for the first time.
-- Execute as postgres superuser:
--   docker exec -i finmesh_postgres psql -U postgres -f platform/infrastructure/init.sql
-- ============================================================

-- Create database
CREATE DATABASE finmesh;

-- Create application user
CREATE USER datamesh WITH PASSWORD 'datamesh';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE finmesh TO datamesh;

-- Connect to finmesh and grant schema privileges
\connect finmesh

GRANT ALL ON SCHEMA public TO datamesh;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO datamesh;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO datamesh;
