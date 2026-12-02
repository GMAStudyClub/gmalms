import os

with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

helper_block = '''
import re
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

class _PgCursor:
    def __init__(self, cur):
        self.cur = cur

    def _adapt_sql(self, sql):
        q = sql.replace("?", "%s")
        q = re.sub(r"\\bINTEGER\\s+PRIMARY\\s+KEY\\s+AUTOINCREMENT\\b", "SERIAL PRIMARY KEY", q, flags=re.IGNORECASE)
        q = re.sub(r"\\bAUTOINCREMENT\\b", "", q, flags=re.IGNORECASE)
        q = re.sub(r"\\bINSERT\\s+OR\\s+IGNORE\\s+INTO\\b", "INSERT INTO", q, flags=re.IGNORECASE)
        if re.search(r"\\bINSERT\\s+OR\\s+IGNORE\\s+INTO\\b", sql, flags=re.IGNORECASE) and "ON CONFLICT" not in q.upper():
            q = q.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
        return q

    def execute(self, sql, params=()):
        self.cur.execute(self._adapt_sql(sql), params)
        return self

    def executemany(self, sql, seq_of_params):
        self.cur.executemany(self._adapt_sql(sql), seq_of_params)
        return self

    def fetchone(self):
        return self.cur.fetchone()

    def fetchall(self):
        return self.cur.fetchall()

    def __getattr__(self, name):
        return getattr(self.cur, name)

class _PgConn:
    def __init__(self, conn):
        self.conn = conn

    def cursor(self):
        return _PgCursor(self.conn.cursor(cursor_factory=RealDictCursor))

    def execute(self, sql, params=()):
        cur = self.cursor()
        return cur.execute(sql, params)

    def executemany(self, sql, seq_of_params):
        cur = self.cursor()
        return cur.executemany(sql, seq_of_params)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()

    def __getattr__(self, name):
        return getattr(self.conn, name)
'''

old_get_db = '''def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn'''

new_get_db = helper_block + '''
def get_db():
    if DATABASE_URL:
        pg_url = DATABASE_URL
        if pg_url.startswith("postgres://"):
            pg_url = pg_url.replace("postgres://", "postgresql://", 1)
        return _PgConn(psycopg2.connect(pg_url))
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn'''

if old_get_db not in src:
    raise RuntimeError("Could not find exact get_db() block in app.py")

src = src.replace(old_get_db, new_get_db, 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Patched _PgConn.execute successfully.")
