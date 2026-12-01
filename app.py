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


def get_db():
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
    display: inline-block; padding: 7px 12px; border-radius: 7px; border: none;
    text-decoration: none; font-size: 0.85rem; font-weight: 600; cursor: pointer;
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
  .note { font-size: 0.85rem; color: #4b5563; margin-top: 10px; line-height: 1.5; }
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
      {% if session.get("role") == "admin" %}
        <a class="btn btn-success" href="/admin">Admin Control Panel (Full Access)</a>
        <a class="btn btn-dark" href="/logout">Logout</a>
      {% else %}
        <a class="btn btn-primary" href="/login">School Admin Login</a>
      {% endif %}
    </div>
  </div>

  <div class="container">
    <div class="card">
      <form method="get" action="/">
        <label for="stream-select" class="selector-label">ဘာသာတွဲ ရွေးချယ်မယ်</label>
        <select id="stream-select" name="stream" class="form-control" onchange="this.form.submit()">
          {% for code, info in streams.items() %}
            <option value="{{ code }}" {% if code == active_code %}selected{% endif %}>
              {{ info.name }}
            </option>
          {% endfor %}
        </select>
      </form>
    </div>

    <div class="card hero">
      <h2 style="margin:0 0 6px 0;">{{ active_stream.name }}</h2>
      <div>Completion: <strong>{{ completion }}%</strong> ({{ done_count }}/{{ total_count }})</div>
      <div class="meta-grid">
        <div><strong>ID:</strong> STU-2026-001</div>
        <div><strong>Name:</strong> Aung Myo</div>
        <div><strong>Class:</strong> Grade 12-A</div>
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
  </div>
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
      <h3 style="margin:0 0 10px 0;">ကျောင်းသားစာရင်း Control Panel</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Student ID</th>
              <th>Name</th>
              <th>Class</th>
              <th>Stream</th>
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
        <h4 style="margin:0 0 8px 0;">ကျောင်းသားအသစ် ထည့်သွင်းရန်</h4>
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
</body>
</html>
"""


@app.route("/")
def index():
    init_db()
    code = request.args.get("stream", "STEAMS-1")
    if code not in STREAMS:
        code = "STEAMS-1"

    conn = get_db()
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
        lessons=lessons,
        done_count=done_count,
        total_count=total_count,
        completion=completion,
    )


@app.route("/toggle", methods=["POST"])
def toggle():
    init_db()
    lesson_id = request.form.get("id")
    stream_code = request.form.get("stream", "STEAMS-1")
    conn = get_db()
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
    student_code = request.form.get("student_code", "").strip()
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
        return redirect(url_for("admin_panel", ok=f"ကျောင်းသား {student_code} ({name}) ထည့်သွင်းပြီးပါပြီ။"))
    except sqlite3.IntegrityError:
        conn.close()
        return redirect(url_for("admin_panel", err=f"Student ID {student_code} ရှိပြီးသား ဖြစ်နေပါသည်။"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
