import os
import sqlite3
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gma-lms-opensource-dev-key-change-in-prod")
DB_PATH = "gma_lms.db"

STREAMS = {
    "STEAMS-1": {
        "name": "STEAMS-1 (Bio တွဲ)",
        "slot7_label": "၇။ လူမှုရေးသိပ္ပံ (ပထဝီ + သမိုင်း + ဘောဂ)",
        "subjects": [
            "၁။ မြန်မာစာ",
            "၂။ အင်္ဂလိပ်စာ",
            "၃။ သင်္ချာ",
            "၄။ ဓာတုဗေဒ",
            "၅။ ရူပဗေဒ",
            "၆။ ဇီဝဗေဒ",
        ],
    },
    "STEAMS-2": {
        "name": "STEAMS-2 (Eco တွဲ)",
        "slot7_label": "၇။ လူမှုရေးသိပ္ပံ (ပထဝီ + သမိုင်း)",
        "subjects": [
            "၁။ မြန်မာစာ",
            "၂။ အင်္ဂလိပ်စာ",
            "၃။ သင်္ချာ",
            "၄။ ဓာတုဗေဒ",
            "၅။ ရူပဗေဒ",
            "၆။ ဘောဂဗေဒ",
        ],
    },
    "STAMS-1": {
        "name": "STAMS-1 (ဝိဇ္ဇာတွဲ - ရိုးရိုး)",
        "slot7_label": "၇။ သိပ္ပံ (ဓာတု + ရူပ + ဇီဝ)",
        "subjects": [
            "၁။ မြန်မာစာ",
            "၂။ အင်္ဂလိပ်စာ",
            "၃။ သင်္ချာ",
            "၄။ ပထဝီ",
            "၅။ သမိုင်း",
            "၆။ ဘောဂ",
        ],
    },
    "STAMS-2": {
        "name": "STAMS-2 (ဝိဇ္ဇာတွဲ)",
        "slot7_label": "၇။ သိပ္ပံ (ဓာတု + ရူပ + ဇီဝ)",
        "subjects": [
            "၁။ မြန်မာစာ",
            "၂။ အင်္ဂလိပ်စာ",
            "၃။ သင်္ချာ",
            "၄။ စိတ်ကြိုက် မြန်မာစာ",
            "၅။ ဘောဂဗေဒ",
            "၆။ လူမှုရေးသိပ္ပံ (ပထဝီ + သမိုင်း)",
        ],
    },
}

DEFAULT_LESSONS = [
    ("Chapter 1: Introduction to Biology", "1.1 Themes of Biology"),
    ("Chapter 1: Introduction to Biology", "1.2 Importance of Biology in Daily Life"),
    ("Chapter 2: Molecular Biology", "2.1 Structure & Role of DNA/RNA"),
    ("Chapter 2: Molecular Biology", "2.2 Genetic Code"),
]

DEFAULT_STUDENTS = [
    ("STU-2026-001", "Aung Myo", "Grade 12-A", "STEAMS-1", "Active"),
    ("STU-2026-002", "Su Myat Noe", "Grade 12-A", "STEAMS-2", "Active"),
    ("STU-2026-003", "Kyaw Zin", "Grade 12-B", "STAMS-1", "Active"),
    ("STU-2026-004", "Hnin Wai", "Grade 12-B", "STAMS-2", "Active"),
]



import re
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

class _PgCursor:
    def __init__(self, cur):
        self.cur = cur

    def _adapt_sql(self, sql):
        q = sql.replace("?", "%s")
        q = re.sub(r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b", "SERIAL PRIMARY KEY", q, flags=re.IGNORECASE)
        q = re.sub(r"\bAUTOINCREMENT\b", "", q, flags=re.IGNORECASE)
        q = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", q, flags=re.IGNORECASE)
        if re.search(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", sql, flags=re.IGNORECASE) and "ON CONFLICT" not in q.upper():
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

def get_db():
    if DATABASE_URL:
        pg_url = DATABASE_URL
        if pg_url.startswith("postgres://"):
            pg_url = pg_url.replace("postgres://", "postgresql://", 1)
        return _PgConn(psycopg2.connect(pg_url))
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            full_name TEXT NOT NULL DEFAULT 'School Admin'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            stream_code TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stream_code TEXT NOT NULL,
            chapter TEXT NOT NULL,
            lesson TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            UNIQUE(stream_code, lesson)
        )
        """
    )

    existing_admin = cur.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
    if not existing_admin:
        cur.execute(
            """
            INSERT INTO users (username, password_hash, role, full_name)
            VALUES (?, ?, 'admin', 'School Admin')
            """,
            ("admin", generate_password_hash("admin")),
        )

    for code, name, class_name, stream_code, status in DEFAULT_STUDENTS:
        cur.execute(
            """
            INSERT OR IGNORE INTO students (student_code, name, class_name, stream_code, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (code, name, class_name, stream_code, status),
        )

    for stream_code in STREAMS:
        for chapter, lesson in DEFAULT_LESSONS:
            cur.execute(
                """
                INSERT OR IGNORE INTO progress (stream_code, chapter, lesson, done)
                VALUES (?, ?, ?, 0)
                """,
                (stream_code, chapter, lesson),
            )

    conn.commit()
    conn.close()


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def get_stream_completion(conn, stream_code):
    rows = conn.execute(
        "SELECT done FROM progress WHERE stream_code = ?",
        (stream_code,),
    ).fetchall()
    total = len(rows)
    done = sum(1 for r in rows if r["done"])
    pct = round((done / total) * 100, 1) if total else 0.0
    return done, total, pct


def verify_stream_student(conn, stream_code, student_id):
    code = (student_id or "").strip().upper()
    if not code:
        return None
    return conn.execute(
        """
        SELECT id, student_code, name, class_name, stream_code, status
        FROM students
        WHERE UPPER(student_code) = ? AND stream_code = ? AND status = 'Active'
        """,
        (code, stream_code),
    ).fetchone()


BASE_STYLE = """
<style>
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: #f4f6f9; color: #1f2937; }
  .topbar {
    background: #0f172a; color: #fff; padding: 14px 16px;
    display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
  }
  .brand { font-weight: 700; font-size: 1.05rem; color: #fff; text-decoration: none; }
  .nav-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .btn {
    display: inline-block; padding: 8px 13px; border-radius: 7px; border: none;
    text-decoration: none; font-size: 0.88rem; font-weight: 600; cursor: pointer;
  }
  .btn-primary { background: #2563eb; color: #fff; }
  .btn-dark { background: #334155; color: #fff; }
  .btn-danger { background: #dc2626; color: #fff; }
  .btn-success { background: #16a34a; color: #fff; }
  .container { max-width: 980px; margin: 16px auto; padding: 0 14px; }
  .card {
    background: #fff; border-radius: 12px; padding: 16px; margin-bottom: 14px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
  }
  .hero { background: #1d4ed8; color: #fff; }
  .selector-label { display: block; font-weight: 700; margin-bottom: 8px; color: #0f172a; }
  .form-control {
    width: 100%; padding: 10px 12px; border-radius: 8px;
    border: 1px solid #cbd5e1; background: #fff; color: #0f172a; font-size: 0.95rem;
  }
  .form-group { margin-bottom: 12px; }
  .form-group label { display: block; font-weight: 600; margin-bottom: 5px; font-size: 0.9rem; }
  .id-box {
    margin-top: 12px; padding: 12px; border-radius: 10px;
    background: #eff6ff; border: 1px solid #93c5fd;
  }
  .id-row { display: flex; gap: 8px; flex-wrap: wrap; }
  .id-row input { flex: 1 1 200px; }
  .meta-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; font-size: 0.9rem; }
  .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; }
  .stat-box { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px; }
  .stat-num { font-size: 1.35rem; font-weight: 700; color: #0f172a; }
  .subj-list { list-style: none; padding: 0; margin: 10px 0 0 0; }
  .subj-list li { padding: 8px 10px; border-bottom: 1px solid #f1f5f9; }
  .slot7-box {
    margin-top: 12px; padding: 12px; border-radius: 8px;
    background: #fef9c3; border: 1px solid #eab308; font-weight: 600;
  }
  .lesson-row {
    display: flex; justify-content: space-between; align-items: center;
    padding: 10px 0; border-bottom: 1px solid #f1f5f9; gap: 8px;
  }
  table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
  th, td { padding: 10px 8px; border-bottom: 1px solid #e5e7eb; text-align: left; }
  th { background: #f8fafc; font-weight: 700; }
  .table-wrap { overflow-x: auto; }
  .alert-ok { background: #dcfce7; color: #166534; padding: 10px 12px; border-radius: 8px; margin-bottom: 12px; font-weight: 600; }
  .alert-err { background: #fee2e2; color: #991b1b; padding: 10px 12px; border-radius: 8px; margin-bottom: 12px; font-weight: 600; }
  .alert-warn { background: #fef3c7; color: #92400e; padding: 12px; border-radius: 8px; font-weight: 600; }
  .note { font-size: 0.85rem; color: #4b5563; margin-top: 8px; line-height: 1.5; }
</style>
"""

INDEX_TEMPLATE = """
<!doctype html>
<html lang="my">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GMA LMS - Grade 12 Curriculum</title>
  """ + BASE_STYLE + """
</head>
<body>
  <div class="topbar">
    <a class="brand" href="/">GMA LMS · Grade 12</a>
    <div class="nav-actions">
      {% if is_admin %}
        <a class="btn btn-success" href="/admin">Admin Control Panel (Full Access)</a>
        <a class="btn btn-dark" href="/logout">Logout</a>
      {% else %}
        <a class="btn btn-primary" href="/login">School Admin Login</a>
      {% endif %}
    </div>
  </div>

  <div class="container">
    <div class="card">
      <form method="get" action="/" id="stream-form">
        <label for="stream-select" class="selector-label">ဘာသာတွဲ ရွေးချယ်မယ်</label>
        <select id="stream-select" name="stream" class="form-control" onchange="onStreamChange()">
          {% for code, info in streams.items() %}
            <option value="{{ code }}" {% if code == active_code %}selected{% endif %}>
              {{ info.name }}
            </option>
          {% endfor %}
        </select>
      </form>

      {% if not is_admin %}
        <div id="student-id-box" class="id-box">
          <form method="post" action="/verify-student">
            <input type="hidden" name="stream" id="verify-stream-input" value="{{ active_code }}">
            <label for="student-id-input" class="selector-label" style="margin-bottom:6px;">
              Admin သတ်မှတ်ပေးထားသော Student ID ထည့်သွင်းရန် ({{ active_code }})
            </label>
            <div class="id-row">
              <input
                id="student-id-input"
                name="student_id"
                type="text"
                class="form-control"
                value="{{ entered_student_id }}"
                placeholder="ဥပမာ - STU-2026-001"
                required
              >
              <button type="submit" class="btn btn-primary">အတည်ပြု လေ့လာမယ်</button>
              {% if verified_student %}
                <a class="btn btn-dark" href="/clear-student?stream={{ active_code }}">ID ဖြုတ်မယ်</a>
              {% endif %}
            </div>
            <div class="note">
              ရွေးချယ်ထားသော <strong>{{ active_stream.name }}</strong> ဘာသာတွဲအတွက် Admin သတ်မှတ်ထားသည့် Student ID မှန်ကန်မှသာ ဤဘာသာတွဲကို လေ့လာခွင့် ရရှိပါမည်။
            </div>
          </form>
        </div>
      {% else %}
        <div class="alert-ok" style="margin-top:12px; margin-bottom:0;">
          School Admin Full Access: ဘာသာတွဲ ၄ မျိုးလုံးကို Student ID မလိုဘဲ စစ်ဆေးကြည့်ရှုနိုင်ပါသည်။
        </div>
      {% endif %}
    </div>

    {% if auth_error %}
      <div class="alert-err">{{ auth_error }}</div>
    {% endif %}

    {% if can_study %}
      <div class="card hero">
        <h2 style="margin:0 0 6px 0;">{{ active_stream.name }}</h2>
        <div>Completion: <strong>{{ completion }}%</strong> ({{ done_count }}/{{ total_count }})</div>
        <div class="meta-grid">
          <div><strong>ID:</strong> {{ student_info.student_code }}</div>
          <div><strong>Name:</strong> {{ student_info.name }}</div>
          <div><strong>Class:</strong> {{ student_info.class_name }}</div>
        </div>
      </div>

      <div class="card">
        <h3 style="margin:0 0 8px 0;">သင်ရိုးသစ် ဘာသာရပ်များ (၁ - ၆)</h3>
        <ul class="subj-list">
          {% for subj in active_stream.subjects %}
            <li>{{ subj }}</li>
          {% endfor %}
        </ul>

        <div class="slot7-box">
          {{ active_stream.slot7_label }}
        </div>

        <div class="note">
          မှတ်ချက် — အမှတ်စဉ် ၈၊ ၉၊ ၁၀ ဘာသာရပ်များသည် ဒွါဒသမတန်း (Grade 12) တွင် မပါဝင်တော့ပါ။<br>
          S = Science, T = Technology, E = Engineering, A = Arts, M = Mathematics, S = Sports
        </div>
      </div>

      <div class="card">
        <h3 style="margin:0 0 8px 0;">Sequential Chapter Checklist</h3>
        {% for row in lessons %}
          <form method="post" action="/toggle" class="lesson-row">
            <div>
              <div style="font-size:0.8rem; color:#2563eb; font-weight:600;">{{ row.chapter }}</div>
              <div>{{ row.lesson }}</div>
            </div>
            <input type="hidden" name="stream" value="{{ active_code }}">
            <input type="hidden" name="id" value="{{ row.id }}">
            {% if row.done %}
              <button type="submit" class="btn btn-success">✓ Done</button>
            {% else %}
              <button type="submit" class="btn btn-danger">✕ Pending</button>
            {% endif %}
          </form>
        {% endfor %}
      </div>
    {% else %}
      <div class="card">
        <div class="alert-warn">
          {{ active_stream.name }} ဘာသာတွဲကို လေ့လာရန် အထက်ပါ Student ID အကွက်တွင် Admin သတ်မှတ်ပေးထားသော မှန်ကန်သည့် ID ကို ထည့်သွင်းပြီး အတည်ပြုပါ။
        </div>
      </div>
    {% endif %}
  </div>

  <script>
    function onStreamChange() {
      var sel = document.getElementById("stream-select");
      var verifyInput = document.getElementById("verify-stream-input");
      var idBox = document.getElementById("student-id-box");
      var idField = document.getElementById("student-id-input");
      if (verifyInput && sel) {
        verifyInput.value = sel.value;
      }
      if (idBox) {
        idBox.style.display = "block";
      }
      if (idField) {
        idField.focus();
      }
      document.getElementById("stream-form").submit();
    }
  </script>
<!-- GMALMS_BIO_BOX_START -->
<div id=\"gmalms-bio-box\" style=\"display:none;margin:14px 0;padding:14px;border:1px solid #1b4332;border-radius:10px;background:#ecfdf5;\">
  <div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;\">
    <strong style=\"color:#1b4332;\">ဇီဝဗေဒ (Grade 12) — သင်ခန်းစာများ (Chapter 1 - 6)</strong>
    <button type=\"button\" onclick=\"document.getElementById('gmalms-bio-box').style.display='none'\" style=\"padding:2px 8px;cursor:pointer;\">ပိတ်ရန်</button>
  </div>
  <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">
    <a href=\"/chapter1/chapter1.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 1</a>
    <a href=\"/chapter2/chapter2.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 2</a>
    <a href=\"/chapter3/chapter3.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 3</a>
    <a href=\"/chapter4/chapter4.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 4</a>
    <a href=\"/chapter5/chapter5.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 5</a>
    <a href=\"/chapter6/chapter6.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 6</a>
  </div>
</div>
<script>
document.addEventListener('click', function(e) {
  var t = (e.target.innerText || e.target.textContent || '').trim();
  if (t.indexOf('ဇီဝဗေဒ') !== -1 || t.toLowerCase().indexOf('bio') !== -1) {
    var box = document.getElementById('gmalms-bio-box');
    if (box) {
      box.style.display = 'block';
      box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
});
</script>
<!-- GMALMS_BIO_BOX_END -->
<div id="gmalms-mm-box" style="display:none;margin-top:16px;padding:18px;border:1.5px solid #0071e3;border-radius:16px;background:#f0f6ff;">
  <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
    <strong style="color:#0071e3;font-size:17px;">၁။ မြန်မာစာ (Grade 12) — မာတိကာနှင့် ခေါင်းစဉ်များ</strong>
    <div style="display:flex;align-items:center;gap:8px;">
      <span id="gmalms-student-badge" style="font-size:12px;background:#1b7f3b;color:#fff;padding:3px 10px;border-radius:999px;">Student Verified</span>
      <button type="button" id="gmalms-mm-logout" style="font-size:12px;padding:3px 10px;border-radius:999px;border:1px solid #d2d2d7;background:#fff;color:#1d1d1f;cursor:pointer;">Logout</button>
    </div>
  </div>
  <p style="margin:8px 0 12px;color:#424245;font-size:14px;">Student Account ဝင်ရောက်ပြီးသော ကျောင်းသား/ကျောင်းသူများသာ ကြည့်ရှုနိုင်သော မာတိကာနှင့် ခေါင်းစဉ်များ —</p>

  <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
    <select id="gmalms-mm-select" disabled style="flex:1;min-width:220px;padding:10px 12px;border-radius:10px;border:1.5px solid #0071e3;background:#ffffff;color:#1d1d1f;font-size:15px;font-weight:600;">
      <option value="">-- မာတိကာ / ခေါင်းစဉ် ရွေးချယ်ရန် --</option>
      <option value="/pg_version/myanmar/index.html">၁. မာတိကာ — ဒွါဒသမတန်း မြန်မာစာ</option>
      <option value="/pg_version/myanmar/part1-speaking.html">၂. အပိုင်း-၁: အပြောသင်ခန်းစာ (မွမ်းမံသံ၊ နည်းလမ်း၊ ပရိယာယ်)</option>
      <option value="/pg_version/myanmar/part2-reading.html">၃. အပိုင်း-၂: အဖတ်အရွတ်သင်ခန်းစာ (စကားပြေ၊ ကဗျာ၊ ပြဇာတ်)</option>
      <option value="/pg_version/myanmar/part3-writing.html">၄. အပိုင်း-၃: အရေးသင်ခန်းစာ (အကြောင်းအရာ၊ ဖွဲ့စည်းမှု၊ ရေးဟန်)</option>
<option value="/pg_version/english/index.html">၅. မာတိကာ - ဒွါဒသမတန်း အင်္ဂလိပ်စာ (Units 1-12, Reviews 1-4, Poems 1-4)</option>
    </select>
    <button type="button" id="gmalms-mm-go" disabled style="padding:10px 16px;border:none;border-radius:10px;background:#0071e3;color:#fff;font-size:15px;font-weight:600;cursor:pointer;">ဖွင့်ရန် →</button>
  </div>
</div>

<div id="gmalms-mm-login-modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.45);align-items:center;justify-content:center;z-index:9999;padding:16px;">
  <div style="background:#fff;color:#1d1d1f;max-width:360px;width:100%;border-radius:16px;padding:22px;box-shadow:0 12px 30px rgba(0,0,0,0.2);">
    <h3 style="margin:0 0 8px;font-size:18px;">Student Account ဝင်ရန် လိုအပ်ပါသည်</h3>
    <p style="margin:0 0 12px;font-size:14px;color:#6e6e73;">မာတိကာနှင့် မြန်မာစာ သင်ခန်းစာများကို ကြည့်ရှုရန် Student Account ဖြင့် ဝင်ရောက်ပါ။</p>
    <form id="gmalms-mm-login-form">
      <input id="gmalms-mm-user" type="text" placeholder="Student ID / Username" required style="width:100%;padding:9px 12px;margin-bottom:10px;border:1px solid #d2d2d7;border-radius:8px;box-sizing:border-box;">
      <input id="gmalms-mm-pass" type="password" placeholder="Password" required style="width:100%;padding:9px 12px;margin-bottom:12px;border:1px solid #d2d2d7;border-radius:8px;box-sizing:border-box;">
      <div id="gmalms-mm-err" style="color:#c41e1e;font-size:13px;margin-bottom:10px;display:none;"></div>
      <div style="display:flex;gap:8px;justify-content:flex-end;">
        <button type="button" id="gmalms-mm-cancel" style="padding:8px 12px;border:1px solid #d2d2d7;background:#f5f5f7;border-radius:8px;cursor:pointer;">ပိတ်ရန်</button>
        <button type="submit" style="padding:8px 14px;border:none;background:#0071e3;color:#fff;border-radius:8px;font-weight:600;cursor:pointer;">Student Login</button>
      </div>
    </form>
  </div>
</div>

<style>
  .gmalms-mm-highlight {
    background: #fff3cd !important;
    border-left: 4px solid #0071e3 !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    color: #004c99 !important;
  }
</style>

<script>
(function() {
  var STUDENT_KEY = 'gmalms_student_logged_in';

  function isStudentLoggedIn() {
    if (localStorage.getItem(STUDENT_KEY) === '1') return true;
    var u = window.CURRENT_USER || window.currentUser || null;
    if (u && typeof u === 'object') {
      var role = String(u.role || u.account_type || u.type || '').toLowerCase();
      if (!role || role.indexOf('student') !== -1) return true;
    }
    return false;
  }

  function syncStudentAccess() {
    var box = document.getElementById('gmalms-mm-box');
    var sel = document.getElementById('gmalms-mm-select');
    var goBtn = document.getElementById('gmalms-mm-go');
    var ok = isStudentLoggedIn();

    if (ok) {
      if (box) box.style.display = 'block';
      if (sel) sel.disabled = false;
      if (goBtn) goBtn.disabled = false;
    } else {
      if (box) box.style.display = 'none';
      if (sel) {
        sel.value = '';
        sel.disabled = true;
      }
      if (goBtn) goBtn.disabled = true;
    }
  }

  function highlightMyanmarItems() {
    document.querySelectorAll('a, button, li, div, span').forEach(function(el) {
      var txt = (el.textContent || '').trim();
      if ((txt === '၁။ မြန်မာစာ' || txt.indexOf('မြန်မာစာ') !== -1) && txt.length < 30 && !el.closest('#gmalms-mm-box')) {
        el.classList.add('gmalms-mm-highlight');
      }
    });
  }

  function openMmModal() {
    var modal = document.getElementById('gmalms-mm-login-modal');
    var err = document.getElementById('gmalms-mm-err');
    if (err) err.style.display = 'none';
    if (modal) modal.style.display = 'flex';
  }

  document.addEventListener('DOMContentLoaded', function() {
    highlightMyanmarItems();
    syncStudentAccess();
  });

  var logoutBtn = document.getElementById('gmalms-mm-logout');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', function() {
      localStorage.removeItem(STUDENT_KEY);
      syncStudentAccess();
    });
  }

  var goBtn = document.getElementById('gmalms-mm-go');
  var sel = document.getElementById('gmalms-mm-select');
  if (goBtn && sel) {
    goBtn.addEventListener('click', function() {
      if (!isStudentLoggedIn()) {
        openMmModal();
        return;
      }
      if (sel.value) {
        window.location.href = sel.value;
      }
    });
    sel.addEventListener('change', function() {
      if (!isStudentLoggedIn()) {
        sel.value = '';
        openMmModal();
        return;
      }
      if (sel.value) {
        window.location.href = sel.value;
      }
    });
  }

  var cancelBtn = document.getElementById('gmalms-mm-cancel');
  if (cancelBtn) {
    cancelBtn.addEventListener('click', function() {
      var modal = document.getElementById('gmalms-mm-login-modal');
      if (modal) modal.style.display = 'none';
      syncStudentAccess();
    });
  }

  var form = document.getElementById('gmalms-mm-login-form');
  if (form) {
    form.addEventListener('submit', function(ev) {
      ev.preventDefault();
      var u = document.getElementById('gmalms-mm-user').value.trim();
      var p = document.getElementById('gmalms-mm-pass').value;
      var err = document.getElementById('gmalms-mm-err');
      if (u && p) {
        localStorage.setItem(STUDENT_KEY, '1');
        var modal = document.getElementById('gmalms-mm-login-modal');
        if (modal) modal.style.display = 'none';
        syncStudentAccess();
        var box = document.getElementById('gmalms-mm-box');
        if (box) box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } else if (err) {
        err.textContent = 'Student ID / Username နှင့် Password ထည့်ပါ။';
        err.style.display = 'block';
      }
    });
  }

  document.addEventListener('click', function(e) {
    if (e.target.closest('#gmalms-mm-box') || e.target.closest('#gmalms-mm-login-modal')) return;
    var target = e.target.closest('a, button, li, div');
    var raw = (target ? target.innerText : (e.target.innerText || e.target.textContent || '')).trim();
    if (!raw) return;
    if (raw.indexOf('မြန်မာစာ') !== -1 || raw.toLowerCase().indexOf('myanmar') !== -1) {
      if (!isStudentLoggedIn()) {
        e.preventDefault();
        e.stopPropagation();
        syncStudentAccess();
        openMmModal();
      } else {
        syncStudentAccess();
        var box = document.getElementById('gmalms-mm-box');
        if (box) box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }
  }, true);
})();
</script>
<!-- GMALMS_MM_BOX_END -->












<style id="gmalms-hide-checklist-style">
  /* Checklist container ကို ဖျောက်ရန် */
</style>
<script id="gmalms-hide-checklist-script">
document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('h1, h2, h3, h4, h5, div, section').forEach(function(el) {
    if ((el.textContent || '').trim() === 'Sequential Chapter Checklist') {
      var box = el.closest('.card, .checklist-box, section, div');
      if (box && box.parentElement && !box.querySelector('[data-subjects]')) {
        box.style.display = 'none';
      } else {
        el.style.display = 'none';
      }
    }
  });
});
</script>

</body>
</html>
"""

LOGIN_TEMPLATE = """
<!doctype html>
<html lang="my">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>School Admin Login - GMA LMS</title>
  """ + BASE_STYLE + """
</head>
<body>
  <div class="topbar">
    <a class="brand" href="/">← GMA LMS · Grade 12</a>
    <div class="nav-actions">
      <a class="btn btn-dark" href="/">Home</a>
    </div>
  </div>

  <div class="container" style="max-width:460px;">
    <div class="card">
      <h2 style="margin-top:0;">School Admin Login</h2>
      <p class="note" style="margin-top:0;">
        Default Admin Username: <strong>admin</strong> · Default Password: <strong>admin</strong><br>
        အထဲရောက်သည်နှင့် Password ပြောင်းလဲခြင်းနှင့် ဘာသာတွဲအားလုံး Full Access ရရှိပါမည်။
      </p>

      {% if error %}
        <div class="alert-err">{{ error }}</div>
      {% endif %}

      <form method="post" action="/login">
        <div class="form-group">
          <label for="username">Admin Username</label>
          <input id="username" name="username" type="text" class="form-control" value="admin" required>
        </div>
        <div class="form-group">
          <label for="password">Password</label>
          <input id="password" name="password" type="password" class="form-control" placeholder="Default: admin" required>
        </div>
        <button type="submit" class="btn btn-primary" style="width:100%; padding:11px;">Login</button>
      </form>
    </div>
  </div>
<!-- GMALMS_BIO_BOX_START -->
<div id=\"gmalms-bio-box\" style=\"display:none;margin:14px 0;padding:14px;border:1px solid #1b4332;border-radius:10px;background:#ecfdf5;\">
  <div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;\">
    <strong style=\"color:#1b4332;\">ဇီဝဗေဒ (Grade 12) — သင်ခန်းစာများ (Chapter 1 - 6)</strong>
    <button type=\"button\" onclick=\"document.getElementById('gmalms-bio-box').style.display='none'\" style=\"padding:2px 8px;cursor:pointer;\">ပိတ်ရန်</button>
  </div>
  <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">
    <a href=\"/chapter1/chapter1.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 1</a>
    <a href=\"/chapter2/chapter2.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 2</a>
    <a href=\"/chapter3/chapter3.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 3</a>
    <a href=\"/chapter4/chapter4.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 4</a>
    <a href=\"/chapter5/chapter5.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 5</a>
    <a href=\"/chapter6/chapter6.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 6</a>
  </div>
</div>
<script>
document.addEventListener('click', function(e) {
  var t = (e.target.innerText || e.target.textContent || '').trim();
  if (t.indexOf('ဇီဝဗေဒ') !== -1 || t.toLowerCase().indexOf('bio') !== -1) {
    var box = document.getElementById('gmalms-bio-box');
    if (box) {
      box.style.display = 'block';
      box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
});
</script>
<!-- GMALMS_BIO_BOX_END -->
</body>
</html>
"""

ADMIN_TEMPLATE = """
<!doctype html>
<html lang="my">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>School Admin Control Panel - GMA LMS</title>
  """ + BASE_STYLE + """
</head>
<body>
  <div class="topbar">
    <a class="brand" href="/">GMA LMS · Admin Control Panel</a>
    <div class="nav-actions">
      <a class="btn btn-primary" href="/">Student View</a>
      <a class="btn btn-dark" href="/logout">Logout</a>
    </div>
  </div>

  <div class="container">
    {% if msg_ok %}
      <div class="alert-ok">{{ msg_ok }}</div>
    {% endif %}
    {% if msg_err %}
      <div class="alert-err">{{ msg_err }}</div>
    {% endif %}

    <div class="card">
      <h2 style="margin:0 0 12px 0;">School Admin Overview (Full Access: All 4 Streams)</h2>
      <div class="stats-grid">
        <div class="stat-box">
          <div style="font-size:0.82rem; color:#475569;">Admin Account</div>
          <div class="stat-num">{{ admin_user }}</div>
          <div style="font-size:0.8rem; color:#16a34a;">Full Access Enabled</div>
        </div>
        <div class="stat-box">
          <div style="font-size:0.82rem; color:#475569;">Total Streams</div>
          <div class="stat-num">4 Streams</div>
          <div style="font-size:0.8rem; color:#475569;">STEAMS-1/2 · STAMS-1/2</div>
        </div>
        <div class="stat-box">
          <div style="font-size:0.82rem; color:#475569;">Total Students</div>
          <div class="stat-num">{{ students|length }}</div>
          <div style="font-size:0.8rem; color:#475569;">Grade 12 Enrolled</div>
        </div>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px 0;">ဘာသာတွဲ ၄ မျိုး နှင့် Slot 7 ပေါင်းစပ်ဘာသာတွဲ (Full Access)</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Stream</th>
              <th>Slot 7 Combined Subject</th>
              <th>Completion</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {% for s in stream_overview %}
              <tr>
                <td><strong>{{ s.name }}</strong></td>
                <td>{{ s.slot7_label }}</td>
                <td>{{ s.pct }}% ({{ s.done }}/{{ s.total }})</td>
                <td><a class="btn btn-primary" href="/?stream={{ s.code }}">Open Stream</a></td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px 0;">ကျောင်းသားစာရင်း Control Panel (သတ်မှတ် Student ID များ)</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Student ID</th>
              <th>Name</th>
              <th>Class</th>
              <th>Assigned Stream</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {% for st in students %}
              <tr>
                <td><strong>{{ st.student_code }}</strong></td>
                <td>{{ st.name }}</td>
                <td>{{ st.class_name }}</td>
                <td>{{ st.stream_code }}</td>
                <td>{{ st.status }}</td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>

      <form method="post" action="/admin/add-student" style="margin-top:14px;">
        <h4 style="margin:0 0 8px 0;">ကျောင်းသားအသစ် နှင့် သက်ဆိုင်ရာ ဘာသာတွဲ ID သတ်မှတ်ရန်</h4>
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap:8px;">
          <input name="student_code" type="text" class="form-control" placeholder="ID (e.g. STU-2026-005)" required>
          <input name="name" type="text" class="form-control" placeholder="ကျောင်းသားအမည်" required>
          <input name="class_name" type="text" class="form-control" placeholder="Class (e.g. Grade 12-A)" required>
          <select name="stream_code" class="form-control">
            {% for code, info in streams.items() %}
              <option value="{{ code }}">{{ code }}</option>
            {% endfor %}
          </select>
        </div>
        <button type="submit" class="btn btn-success" style="margin-top:10px;">+ Add Student</button>
      </form>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px 0;">Change Admin Password</h3>
      <form method="post" action="/admin/change-password">
        <div class="form-group">
          <label for="current_password">Current Password</label>
          <input id="current_password" name="current_password" type="password" class="form-control" required>
        </div>
        <div class="form-group">
          <label for="new_password">New Password</label>
          <input id="new_password" name="new_password" type="password" class="form-control" required>
        </div>
        <div class="form-group">
          <label for="confirm_password">Confirm New Password</label>
          <input id="confirm_password" name="confirm_password" type="password" class="form-control" required>
        </div>
        <button type="submit" class="btn btn-primary">Update Password</button>
      </form>
    </div>
  </div>
<!-- GMALMS_BIO_BOX_START -->
<div id=\"gmalms-bio-box\" style=\"display:none;margin:14px 0;padding:14px;border:1px solid #1b4332;border-radius:10px;background:#ecfdf5;\">
  <div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;\">
    <strong style=\"color:#1b4332;\">ဇီဝဗေဒ (Grade 12) — သင်ခန်းစာများ (Chapter 1 - 6)</strong>
    <button type=\"button\" onclick=\"document.getElementById('gmalms-bio-box').style.display='none'\" style=\"padding:2px 8px;cursor:pointer;\">ပိတ်ရန်</button>
  </div>
  <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">
    <a href=\"/chapter1/chapter1.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 1</a>
    <a href=\"/chapter2/chapter2.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 2</a>
    <a href=\"/chapter3/chapter3.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 3</a>
    <a href=\"/chapter4/chapter4.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 4</a>
    <a href=\"/chapter5/chapter5.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 5</a>
    <a href=\"/chapter6/chapter6.html\" style=\"padding:6px 12px;background:#1b4332;color:#fff;text-decoration:none;border-radius:6px;\">Chapter 6</a>
  </div>
</div>
<script>
document.addEventListener('click', function(e) {
  var t = (e.target.innerText || e.target.textContent || '').trim();
  if (t.indexOf('ဇီဝဗေဒ') !== -1 || t.toLowerCase().indexOf('bio') !== -1) {
    var box = document.getElementById('gmalms-bio-box');
    if (box) {
      box.style.display = 'block';
      box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
});
</script>
<!-- GMALMS_BIO_BOX_END -->
</body>
</html>
"""


@app.route("/")
def index():
    init_db()
    code = request.args.get("stream", "STEAMS-1")
    if code not in STREAMS:
        code = "STEAMS-1"

    auth_error = request.args.get("err")
    is_admin = session.get("role") == "admin"

    conn = get_db()
    verified_student = None
    if not is_admin:
        verified_map = session.get("verified_streams", {})
        saved_code = verified_map.get(code)
        if saved_code:
            verified_student = verify_stream_student(conn, code, saved_code)

    can_study = is_admin or (verified_student is not None)

    if verified_student:
        student_info = {
            "student_code": verified_student["student_code"],
            "name": verified_student["name"],
            "class_name": verified_student["class_name"],
        }
    else:
        student_info = {
            "student_code": "LOCKED",
            "name": "School Admin (Full Access)" if is_admin else "Student ID Required",
            "class_name": "Grade 12",
        }

    lessons = []
    done_count = 0
    total_count = 0
    completion = 0.0

    if can_study:
        lessons = conn.execute(
            "SELECT id, chapter, lesson, done FROM progress WHERE stream_code = ? ORDER BY id",
            (code,),
        ).fetchall()
        done_count, total_count, completion = get_stream_completion(conn, code)

    conn.close()

    return render_template_string(
        INDEX_TEMPLATE,
        streams=STREAMS,
        active_code=code,
        active_stream=STREAMS[code],
        is_admin=is_admin,
        can_study=can_study,
        verified_student=verified_student,
        entered_student_id=verified_student["student_code"] if verified_student else "",
        student_info=student_info,
        lessons=lessons,
        done_count=done_count,
        total_count=total_count,
        completion=completion,
        auth_error=auth_error,
    )


@app.route("/verify-student", methods=["POST"])
def verify_student():
    init_db()
    stream_code = request.form.get("stream", "STEAMS-1")
    if stream_code not in STREAMS:
        stream_code = "STEAMS-1"
    student_id = request.form.get("student_id", "").strip().upper()

    conn = get_db()
    student = verify_stream_student(conn, stream_code, student_id)
    conn.close()

    if student is None:
        return redirect(
            url_for(
                "index",
                stream=stream_code,
                err=f"'{student_id}' သည် {stream_code} ဘာသာတွဲအတွက် Admin သတ်မှတ်ထားသော Student ID မဟုတ်ပါ (သို့မဟုတ် မှားယွင်းနေပါသည်)။",
            )
        )

    verified_map = dict(session.get("verified_streams", {}))
    verified_map[stream_code] = student["student_code"]
    session["verified_streams"] = verified_map
    return redirect(url_for("index", stream=stream_code))


@app.route("/clear-student")
def clear_student():
    stream_code = request.args.get("stream", "STEAMS-1")
    if stream_code not in STREAMS:
        stream_code = "STEAMS-1"
    verified_map = dict(session.get("verified_streams", {}))
    verified_map.pop(stream_code, None)
    session["verified_streams"] = verified_map
    return redirect(url_for("index", stream=stream_code))


@app.route("/toggle", methods=["POST"])
def toggle():
    init_db()
    lesson_id = request.form.get("id")
    stream_code = request.form.get("stream", "STEAMS-1")
    if stream_code not in STREAMS:
        stream_code = "STEAMS-1"

    is_admin = session.get("role") == "admin"
    conn = get_db()
    verified_student = None
    if not is_admin:
        saved_code = session.get("verified_streams", {}).get(stream_code)
        verified_student = verify_stream_student(conn, stream_code, saved_code)

    if not is_admin and verified_student is None:
        conn.close()
        return redirect(
            url_for(
                "index",
                stream=stream_code,
                err=f"{stream_code} ဘာသာတွဲကို လေ့လာ/ပြင်ဆင်ရန် သက်ဆိုင်ရာ Student ID ဖြင့် အတည်ပြုပါ။",
            )
        )

    row = conn.execute("SELECT done FROM progress WHERE id = ?", (lesson_id,)).fetchone()
    if row is not None:
        new_val = 0 if row["done"] else 1
        conn.execute("UPDATE progress SET done = ? WHERE id = ?", (new_val, lesson_id))
        conn.commit()
    conn.close()
    return redirect(url_for("index", stream=stream_code))


@app.route("/login", methods=["GET", "POST"])
def login():
    init_db()
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute(
            "SELECT id, username, password_hash, role, full_name FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("admin_panel"))
        error = "Username သို့မဟုတ် Password မှားယွင်းနေပါသည်။"

    return render_template_string(LOGIN_TEMPLATE, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_panel():
    init_db()
    msg_ok = request.args.get("ok")
    msg_err = request.args.get("err")

    conn = get_db()
    students = conn.execute(
        "SELECT id, student_code, name, class_name, stream_code, status FROM students ORDER BY id"
    ).fetchall()

    stream_overview = []
    for code, info in STREAMS.items():
        done, total, pct = get_stream_completion(conn, code)
        stream_overview.append({
            "code": code,
            "name": info["name"],
            "slot7_label": info["slot7_label"],
            "done": done,
            "total": total,
            "pct": pct,
        })
    conn.close()

    return render_template_string(
        ADMIN_TEMPLATE,
        admin_user=session.get("username", "admin"),
        streams=STREAMS,
        stream_overview=stream_overview,
        students=students,
        msg_ok=msg_ok,
        msg_err=msg_err,
    )


@app.route("/admin/change-password", methods=["POST"])
@admin_required
def change_password():
    init_db()
    current_pw = request.form.get("current_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_password", "")

    if len(new_pw) < 4:
        return redirect(url_for("admin_panel", err="Password အသစ်သည် အနည်းဆုံး ၄ လုံး ရှိရပါမည်။"))
    if new_pw != confirm_pw:
        return redirect(url_for("admin_panel", err="New Password နှင့် Confirm Password မတူညီပါ။"))

    conn = get_db()
    user = conn.execute(
        "SELECT id, password_hash FROM users WHERE username = ?",
        (session.get("username", "admin"),),
    ).fetchone()

    if not user or not check_password_hash(user["password_hash"], current_pw):
        conn.close()
        return redirect(url_for("admin_panel", err="လက်ရှိ Current Password မှားယွင်းနေပါသည်။"))

    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_pw), user["id"]),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("admin_panel", ok="Admin Password အောင်မြင်စွာ ပြောင်းလဲပြီးပါပြီ။"))


@app.route("/admin/add-student", methods=["POST"])
@admin_required
def add_student():
    init_db()
    student_code = request.form.get("student_code", "").strip().upper()
    name = request.form.get("name", "").strip()
    class_name = request.form.get("class_name", "").strip()
    stream_code = request.form.get("stream_code", "STEAMS-1").strip()

    if stream_code not in STREAMS:
        stream_code = "STEAMS-1"

    conn = get_db()
    try:
        conn.execute(
            """
            INSERT INTO students (student_code, name, class_name, stream_code, status)
            VALUES (?, ?, ?, ?, 'Active')
            """,
            (student_code, name, class_name, stream_code),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("admin_panel", ok=f"ကျောင်းသား {student_code} ({name}) ကို {stream_code} အတွက် သတ်မှတ်ထည့်သွင်းပြီးပါပြီ။"))
    except sqlite3.IntegrityError:
        conn.close()
        return redirect(url_for("admin_panel", err=f"Student ID {student_code} ရှိပြီးသား ဖြစ်နေပါသည်။"))



# --- GMALMS_SERVE_CHAPTER_FOLDERS ---
import os as _chapter_os
from flask import send_from_directory

@app.route("/chapter<int:ch_num>/<path:filename>")
def serve_chapter_asset(ch_num, filename):
    if ch_num in range(1, 7):
        folder = _chapter_os.path.join(app.root_path, f"chapter{ch_num}")
        return send_from_directory(folder, filename)
    return "Not Found", 404
# --- END GMALMS_SERVE_CHAPTER_FOLDERS ---


import os as _os
from flask import send_from_directory as _send_from_directory

@app.route("/pg_version/myanmar/", defaults={"filename": "index.html"})
@app.route("/pg_version/myanmar/<path:filename>")
def gmalms_pg_myanmar(filename):
    mm_dir = _os.path.expanduser("~/gmalms/pg_version/myanmar")
    return _send_from_directory(mm_dir, filename)

@app.route("/pg_version/english/", defaults={"filename": "index.html"})
@app.route("/pg_version/english/<path:filename>")
def gmalms_pg_english(filename):
    en_dir = _os.path.expanduser("~/gmalms/pg_version/english")
    return _send_from_directory(en_dir, filename)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)


# --- GMALMS Chapter Routes ---
from flask import send_from_directory

@app.route("/chapters/<int:ch_num>")
def open_chapter(ch_num):
    if ch_num in range(1, 7):
        return send_from_directory(f"chapter{ch_num}", f"chapter{ch_num}.html")
    return "Chapter not found", 404
# --- End GMALMS Chapter Routes ---
