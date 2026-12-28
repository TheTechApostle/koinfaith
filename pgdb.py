"""Small SQLite-compatibility adapter for KOIN's PostgreSQL backend.

Keeps the existing parameterized SQL API while using psycopg2 underneath.
"""
import os, re
import psycopg2
from psycopg2.extras import DictCursor

IntegrityError = psycopg2.IntegrityError
Row = object

class Cursor:
    def __init__(self, raw):
        self.raw = raw
        self.lastrowid = None
    @property
    def rowcount(self): return self.raw.rowcount
    def fetchone(self): return self.raw.fetchone()
    def fetchall(self): return self.raw.fetchall()
    def __iter__(self): return iter(self.raw)
    def execute(self, sql, params=None):
        self.lastrowid = None
        sql = sql.strip()
        # SQLite schema inspection used by KOIN's upgrade routines.
        m = re.fullmatch(r'pragma\s+table_info\((\w+)\)', sql, re.I)
        if m:
            self.raw.execute("""SELECT ordinal_position-1 AS cid, column_name AS name,
                data_type AS type, CASE WHEN is_nullable='NO' THEN 1 ELSE 0 END AS notnull,
                column_default AS dflt_value, 0 AS pk
                FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s
                ORDER BY ordinal_position""", (m.group(1).lower(),))
            return self
        sql = re.sub(r'\b(w|[a-z_]+)\.rowid\b', r'\1.ctid', sql, flags=re.I)
        sql = re.sub(r"datetime\('now','-12 hours'\)", "to_char(NOW() - INTERVAL '12 hours','YYYY-MM-DD HH24:MI:SS')", sql, flags=re.I)
        mode = None
        if re.match(r'insert\s+or\s+ignore\s+', sql, re.I):
            sql = re.sub(r'insert\s+or\s+ignore\s+', 'INSERT ', sql, count=1, flags=re.I); mode='ignore'
        elif re.match(r'insert\s+or\s+replace\s+', sql, re.I):
            sql = re.sub(r'insert\s+or\s+replace\s+', 'INSERT ', sql, count=1, flags=re.I); mode='replace'
        # Translate SQLite placeholders to psycopg2 placeholders.
        # SQLite numbered placeholders (?1, ?2, ...) may be repeated in a
        # statement; psycopg2 requires one value for every %s occurrence.
        # Expand the parameter sequence accordingly while retaining support
        # for ordinary unnumbered '?' placeholders.
        if params is not None:
            if isinstance(params, dict):
                # Named parameters are passed through unchanged.
                pass
            else:
                values = params if isinstance(params, (tuple, list)) else (params,)
                values = tuple(values)
                numbered = re.findall(r'\?(\d+)', sql)
                max_index = max((int(n) for n in numbered), default=0)
                expanded = []
                next_index = max_index
                def replace_placeholder(match):
                    nonlocal_dummy = None
                    token = match.group(0)
                    if token == '?':
                        # SQLite assigns bare placeholders after the highest
                        # numbered parameter already present in the statement.
                        nonlocal_state[0] += 1
                        index = nonlocal_state[0]
                    else:
                        index = int(token[1:])
                    if index < 1 or index > len(values):
                        raise ValueError(
                            f"SQL placeholder {token} refers to parameter {index}, "
                            f"but only {len(values)} parameter(s) were supplied"
                        )
                    expanded.append(values[index - 1])
                    return '%s'
                nonlocal_state = [max_index]
                sql = re.sub(r'\?\d+|\?', replace_placeholder, sql)
                params = tuple(expanded)
        else:
            # Queries without bound parameters may contain literal percent signs.
            # Only convert '?' placeholders when parameters were supplied.
            pass
        # Add RETURNING id to inserts whose generated id is read by existing KOIN code.
        is_insert = bool(re.match(r'insert\s+into\s+', sql, re.I))
        table_match = re.search(r'insert\s+into\s+([a-z_][a-z0-9_]*)', sql, re.I)
        table = table_match.group(1).lower() if table_match else None
        if mode == 'ignore':
            sql += ' ON CONFLICT DO NOTHING'
        elif mode == 'replace' and table:
            self.raw.execute("""SELECT a.attname FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid
                JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=ANY(i.indkey)
                WHERE i.indisprimary AND t.relname=%s ORDER BY a.attnum""", (table,))
            pk = [r[0] for r in self.raw.fetchall()]
            cols_match = re.search(r'\(([^()]*)\)\s*values\s*\(', sql, re.I|re.S)
            if cols_match:
                cols = [x.strip().strip('"') for x in cols_match.group(1).split(',')]
            else:
                self.raw.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s ORDER BY ordinal_position", (table,))
                cols = [r[0] for r in self.raw.fetchall()]
            if pk and cols:
                updates = [c for c in cols if c not in pk]
                target = ','.join(pk)
                sql += f" ON CONFLICT ({target}) DO UPDATE SET " + ','.join(f'{c}=EXCLUDED.{c}' for c in updates) if updates else f' ON CONFLICT ({target}) DO NOTHING'
            else:
                sql += ' ON CONFLICT DO NOTHING'
        if is_insert and table and not re.search(r'\breturning\b', sql, re.I) and mode != 'ignore':
            self.raw.execute("SELECT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s AND column_name='id')", (table,))
            if self.raw.fetchone()[0]: sql += ' RETURNING id'
        # Do not pass an empty parameter tuple for SQL statements without
        # placeholders. psycopg2 then treats percent signs in SQL literals
        # (for example LIKE '%@%') as parameter-format markers.
        if params is None:
            self.raw.execute(sql)
        else:
            self.raw.execute(sql, params)
        if is_insert and table and mode != 'ignore' and re.search(r'\breturning\s+id\s*$', sql, re.I):
            row = self.raw.fetchone()
            if row: self.lastrowid = row[0]
        return self
    def executemany(self, sql, seq):
        for params in seq: self.execute(sql, params)
        return self

class Connection:
    def __init__(self, dsn):
        self.raw = psycopg2.connect(dsn, cursor_factory=DictCursor)
    def cursor(self): return Cursor(self.raw.cursor())
    def execute(self, sql, params=None): return self.cursor().execute(sql, params)
    def executemany(self, sql, seq): return self.cursor().executemany(sql, seq)
    def executescript(self, script):
        # SQLite's INTEGER PRIMARY KEY autoincrements; map KOIN's id columns to BIGSERIAL.
        script = re.sub(r'\bid\s+integer\s+primary\s+key\b', 'id BIGSERIAL PRIMARY KEY', script, flags=re.I)
        cur = self.cursor()
        for statement in script.split(';'):
            if statement.strip(): cur.execute(statement)
        return cur
    def commit(self): self.raw.commit()
    def rollback(self): self.raw.rollback()
    def close(self): self.raw.close()

def connect(_database=None):
    dsn = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL')
    if not dsn: raise RuntimeError('Set DATABASE_URL to your PostgreSQL connection string.')
    return Connection(dsn)
