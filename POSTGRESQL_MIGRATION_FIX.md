# KOIN PostgreSQL migration – Fix 2

This package includes the earlier `meet_recordings` initialization fix and a fix in `pgdb.py` for SQL statements without parameters. The latter is important for statements containing literal percent signs, such as `LIKE '%@%'`.

## Run locally (Windows CMD)

From the `mcw` directory, set the connection string in the same CMD window:

```cmd
set "DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5433/koin"
```

Check the value (avoid sharing the output publicly because it contains the password):

```cmd
echo %DATABASE_URL%
```

Make sure `walk.db` is in this directory, then run:

```cmd
python migrate_sqlite_to_postgres.py walk.db
```

The migration replaces matching data in the destination PostgreSQL database. Use a fresh/backup destination database and keep the original SQLite file unchanged.
