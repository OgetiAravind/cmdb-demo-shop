#!/bin/sh
# Creates one database and one user per service. Used by docker compose.
# The same SQL is embedded in k8s/postgres.yaml (ConfigMap postgres-init). Keep them in sync.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<-EOSQL
  CREATE USER catalog_user WITH PASSWORD '$CATALOG_DB_PASSWORD';
  CREATE DATABASE catalog OWNER catalog_user;
  CREATE USER orders_user WITH PASSWORD '$ORDERS_DB_PASSWORD';
  CREATE DATABASE orders OWNER orders_user;
EOSQL
