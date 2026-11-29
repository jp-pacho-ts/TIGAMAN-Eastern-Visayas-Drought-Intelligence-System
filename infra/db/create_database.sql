-- TIGAMAN: create the application role and the permanent databases.
-- Run once as the postgres superuser:
--   psql -U postgres -h localhost -v app_password='...' -f infra/db/create_database.sql
-- Safe to re-run: it skips objects that already exist, and it never drops anything.

SELECT format('CREATE ROLE tigaman LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'tigaman') \gexec

-- Main database: real, persistent application data.
SELECT 'CREATE DATABASE tigaman OWNER tigaman ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'tigaman') \gexec

-- Test database: used only by automated tests, wiped on each test run.
SELECT 'CREATE DATABASE tigaman_test OWNER tigaman ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'tigaman_test') \gexec

\connect tigaman
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
ALTER SCHEMA public OWNER TO tigaman;

\connect tigaman_test
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
ALTER SCHEMA public OWNER TO tigaman;
