#!/usr/bin/env bash
# Copy the registry data from your local Postgres into the production (Render) Postgres.
#
# Preview (read-only, default):   PROD_DATABASE_URL='<render external url>' scripts/push_to_production.sh
# Apply:                          APPLY=1 PROD_DATABASE_URL='...' scripts/push_to_production.sh
# Replace existing prod data:     APPLY=1 CONFIRM_REPLACE=1 PROD_DATABASE_URL='...' scripts/push_to_production.sh
#
# Run from backend/ with .env loaded (set -a; source .env; set +a). Needs psql, pg_dump, pg_restore.
# The production schema must already be at the same Alembic revision (Render runs migrations on deploy).
set -euo pipefail

: "${DATABASE_URL:?load backend/.env first (set -a; source .env; set +a)}"
: "${PROD_DATABASE_URL:?set PROD_DATABASE_URL to the Render external database URL}"

clean() { # strip the SQLAlchemy driver suffix, make sure SSL is on for remote hosts
  local u="${1/postgresql+psycopg:/postgresql:}"
  u="${u/postgres:\/\//postgresql://}"
  if [[ "$u" != *"sslmode="* && "$u" != *"localhost"* && "$u" != *"127.0.0.1"* ]]; then
    [[ "$u" == *"?"* ]] && u="$u&sslmode=require" || u="$u?sslmode=require"
  fi
  echo "$u"
}
LOCAL="$(clean "$DATABASE_URL")"
PROD="$(clean "$PROD_DATABASE_URL")"
HOST="$(echo "$PROD" | sed -E 's#.*@([^/:?]+).*#\1#')"
LOCAL_HOST="$(echo "$LOCAL" | sed -E 's#.*@([^/:?]+).*#\1#')"
if [[ "$LOCAL_HOST" != "localhost" && "$LOCAL_HOST" != "127.0.0.1" && "${ALLOW_LOCAL_PROD:-}" != "1" ]]; then
  echo "DATABASE_URL in your environment points at $LOCAL_HOST, not this machine." >&2
  echo "It must be your LOCAL database (the source). Fix backend/.env, reload it, and retry." >&2
  exit 1
fi
if [[ "$LOCAL" == "$PROD" ]]; then echo "Source and destination are the same database." >&2; exit 1; fi
echo "local : $(echo "$LOCAL" | sed -E 's#//[^@]*@#//***@#')"
echo "prod  : host $HOST"
if [[ ( "$HOST" == "localhost" || "$HOST" == "127.0.0.1" ) && "${ALLOW_LOCAL_PROD:-}" != "1" ]]; then
  echo "PROD_DATABASE_URL points at this machine. Use the Render EXTERNAL database URL." >&2; exit 1
fi

q() { psql "$1" -At -c "$2"; }
echo; echo "== local size and largest tables"
q "$LOCAL" "select pg_size_pretty(pg_database_size(current_database()))"
psql "$LOCAL" -At -F '  ' -c "select relname, pg_size_pretty(pg_total_relation_size(relid)) from pg_catalog.pg_statio_user_tables order by pg_total_relation_size(relid) desc limit 6"
LOCAL_BYTES="$(q "$LOCAL" "select pg_database_size(current_database())")"
if (( LOCAL_BYTES > 900*1024*1024 )); then
  echo "Local database is over 900 MB. Free Render Postgres is 1 GB. Upgrade the plan first." >&2; exit 1
fi

LOCAL_REV="$(q "$LOCAL" "select version_num from alembic_version")"
PROD_REV="$(q "$PROD" "select version_num from alembic_version" 2>/dev/null || echo none)"
echo; echo "== alembic revision: local $LOCAL_REV | prod $PROD_REV"
if [[ "$LOCAL_REV" != "$PROD_REV" ]]; then
  echo "Revisions differ. Deploy the latest commit on Render first so its migrations run, then retry." >&2; exit 1
fi

TABLES="underlying_assets issuers issuer_products networks deployments product_classifications provider_aliases deployment_verification_events issuer_identity_events registry_import_records coingecko_rwa_market_observations"
echo; echo "== row counts (local | prod)"
for t in $TABLES; do printf "%-38s %8s | %8s\n" "$t" "$(q "$LOCAL" "select count(*) from $t")" "$(q "$PROD" "select count(*) from $t")"; done
PROD_ROWS="$(q "$PROD" "select (select count(*) from issuers)+(select count(*) from issuer_products)+(select count(*) from deployments)")"

if [[ "${APPLY:-}" != "1" ]]; then echo; echo "preview only, nothing changed"; exit 0; fi

if (( PROD_ROWS > 0 )) && [[ "${CONFIRM_REPLACE:-}" != "1" ]]; then
  echo "Production already holds registry data. Re-run with CONFIRM_REPLACE=1 to replace it." >&2; exit 1
fi

DUMP="$(mktemp /tmp/rwa-dump.XXXXXX)"
trap 'rm -f "$DUMP"' EXIT
echo; echo "== dumping local data"
pg_dump "$LOCAL" --data-only --no-owner --no-privileges -Fc --exclude-table=alembic_version -f "$DUMP"
ls -lh "$DUMP" | awk '{print "dump size:", $5}'

echo "== restoring into production (one transaction, all or nothing)"
if [[ "${CONFIRM_REPLACE:-}" == "1" ]]; then
  psql "$PROD" -v ON_ERROR_STOP=1 -At -c "
    do \$\$ declare r record; begin
      for r in select tablename from pg_tables where schemaname='public' and tablename <> 'alembic_version' loop
        execute format('truncate table %I restart identity cascade', r.tablename);
      end loop; end \$\$;"
fi
pg_restore --data-only --no-owner --no-privileges --single-transaction --exit-on-error -d "$PROD" "$DUMP"

echo; echo "== row counts after (local | prod)"
for t in $TABLES; do printf "%-38s %8s | %8s\n" "$t" "$(q "$LOCAL" "select count(*) from $t")" "$(q "$PROD" "select count(*) from $t")"; done
echo "done"
