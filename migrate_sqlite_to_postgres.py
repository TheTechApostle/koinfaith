"""One-time KOIN data migration: SQLite walk.db -> PostgreSQL DATABASE_URL.

Run from this directory after setting DATABASE_URL:
    python migrate_sqlite_to_postgres.py /path/to/walk.db
This replaces data in the destination KOIN database. Back it up first.
"""
import os, sys, sqlite3
import psycopg2
from psycopg2 import sql

if len(sys.argv) != 2:
    raise SystemExit('Usage: python migrate_sqlite_to_postgres.py /path/to/walk.db')
source = sys.argv[1]
if not os.path.isfile(source): raise SystemExit(f'SQLite file not found: {source}')
dsn = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL')
if not dsn: raise SystemExit('Set DATABASE_URL to the destination PostgreSQL connection string.')
# Importing app creates/upgrades the PostgreSQL schema before data transfer.
import app  # noqa: F401
src = sqlite3.connect(source); src.row_factory = sqlite3.Row
pg = psycopg2.connect(dsn); pg.autocommit = False
try:
    tables = [r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    with pg.cursor() as cur:
        cur.execute('TRUNCATE TABLE ' + ','.join('"'+t.replace('"','""')+'"' for t in tables if t != 'alembic_version') + ' RESTART IDENTITY CASCADE')
        for table in tables:
            cols = [r[1] for r in src.execute(f'PRAGMA table_info("{table}")')]
            if not cols: continue
            rows = src.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows: continue
            query = sql.SQL('INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING').format(
                sql.Identifier(table), sql.SQL(',').join(map(sql.Identifier, cols)),
                sql.SQL(',').join(sql.Placeholder() for _ in cols))
            cur.executemany(query, [tuple(row[c] for c in cols) for row in rows])
            print(f'{table}: {len(rows)} rows')
        # Keep generated IDs above the imported maximum.
        cur.execute("""SELECT table_name, column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND column_default LIKE 'nextval(%'""")
        serials = cur.fetchall()
        for table, column in serials:
            cur.execute(sql.SQL("SELECT setval(pg_get_serial_sequence(%s,%s), COALESCE((SELECT MAX({}) FROM {}),1), EXISTS(SELECT 1 FROM {}))").format(
                sql.Identifier(column), sql.Identifier(table), sql.Identifier(table)), (table, column))
    pg.commit()
    print('Migration completed successfully.')
except Exception:
    pg.rollback(); raise
finally:
    src.close(); pg.close()
