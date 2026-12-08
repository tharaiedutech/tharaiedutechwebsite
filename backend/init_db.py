"""One-time schema bootstrap for a fresh database (used as Render's pre-deploy
command). Safe to run on every deploy: skips entirely if the schema is
already applied, since schema.sql's CREATE TRIGGER statements aren't
idempotent and would error on a second run."""
import os

from dotenv import load_dotenv

load_dotenv()

import psycopg2

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")

# Idempotent additions for databases created before these tables existed.
# Runs on every start, even when the main schema is skipped.
MIGRATIONS_SQL = """
CREATE TABLE IF NOT EXISTS site_visits (
    id BIGSERIAL PRIMARY KEY,
    visitor_id UUID NOT NULL,
    path VARCHAR(200) NOT NULL,
    visited_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_site_visits_visited_at ON site_visits(visited_at DESC);
CREATE INDEX IF NOT EXISTS idx_site_visits_visitor ON site_visits(visitor_id);
"""


def main():
    conn = psycopg2.connect(
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ.get("DB_PASSWORD") or None,
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
    )
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.staff')")
            if cur.fetchone()[0] is not None:
                print("Schema already applied, skipping.")
            else:
                with open(SCHEMA_PATH) as f:
                    cur.execute(f.read())
                print("Schema applied.")
            cur.execute(MIGRATIONS_SQL)
            print("Migrations applied.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
