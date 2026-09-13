import os
import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gma_edtech_pro_secret_key")

DB_FILE = "gma_lms.db"

CURRICULUM = [
    {"chapter": "Chapter 1", "title": "Introduction to Biology", "topics": ["1.1 Themes of Biology", "1.2 Importance of Biology in Daily Life"]},
    {"chapter": "Chapter 2", "title": "Molecular Biology", "topics": ["2.1 Structure & Role of DNA/RNA", "2.2 Genetic Code", "2.3 Protein Synthesis (Transcription & Translation)", "2.4 Molecular Techniques (Recombinant DNA, Golden Rice)"]},
    {"chapter": "Chapter 3", "title": "Transport System in Organisms", "topics": ["3.1 Structure of Transport Tissues (Xylem & Phloem)", "3.2 Water Movement (Apoplast & Symplast)", "3.3 Transpiration & Translocation", "3.5 Mass Transport & Circulatory Systems", "3.7 Mammalian Cardiovascular System & Blood Clotting"]},
    {"chapter": "Chapter 4", "title": "Diseases in Plants and Animals", "topics": ["4.1 Plant Diseases & Control Methods", "4.2 Animal Diseases (Non-infectious & Infectious)"]},
    {"chapter": "Chapter 5", "title": "Coordination and Response", "topics": ["5.1 Plant Growth Regulators & Photoperiodism", "5.3 Human Nervous System & Neurones", "5.4 Sense Organs (Eye)", "5.5 Endocrine System & Hormones"]},
    {"chapter": "Chapter 6", "title": "Biodiversity and Conservation", "topics": ["6.1 Levels & Importance of Biodiversity", "6.2 Forest Diversity & Endangered Species in Myanmar", "6.3 Threats to Biodiversity", "6.4 Conservation Methods & Protected Areas"]}
]

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                topic_id TEXT PRIMARY KEY,
                status INTEGER DEFAULT 0
            )
        """)
        conn.commit()

init_db()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>G12 Biology Pro Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #f4f6f9; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        .card-header { background-color: #0d6efd; color: white; font-weight: bold; }
        .badge-completed { background-color: #198754; }
        .badge-pending { background-color: #dc3545; }
    </style>
</head>
<body class="p-3 p-md-4">
    <div class="container" style="max-width: 850px;">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h4 class="m-0 text-primary fw-bold">GMA LMS - Biology Pro</h4>
            {% if session.get('logged_in') %}
                <a href="/logout" class="btn btn-outline-danger btn-sm">Logout</a>
            {% else %}
                <a href="/login" class="btn btn-outline-primary btn-sm">Admin Login</a>
            {% endif %}
        </div>

        <div class="card shadow-sm mb-4">
            <div class="card-header text-center fs-5">Grade 12 Biology Progress Dashboard</div>
            <div class="card-body">
                <div class="row text-center mb-3">
                    <div class="col-4"><strong>ID:</strong> STU-2026-001</div>
                    <div class="col-4"><strong>Name:</strong> Aung Myo</div>
                    <div class="col-4"><strong>Class:</strong> Grade 12-A</div>
                </div>
                {% set total = progress|length %}
                {% set completed = progress.values()|sum %}
                {% set percent = (completed / total * 100)|round(1) if total > 0 else 0 %}
                <div class="mb-2"><strong>Overall Completion: {{ percent }}%</strong></div>
                <div class="progress mb-3" style="height: 22px;">
                    <div class="progress-bar bg-success" style="width: {{ percent }}%;">{{ percent }}%</div>
                </div>
            </div>
        </div>

        <div class="card shadow-sm">
            <div class="card-header bg-dark text-white">Sequential Chapter Checklist</div>
            <div class="card-body p-0">
                <div class="list-group list-group-flush">
                {% for ch in curriculum %}
                    <div class="list-group-item bg-light text-primary fw-bold">{{ ch.chapter }}: {{ ch.title }}</div>
                    {% for topic in ch.topics %}
                        {% set status = progress.get(topic, 0) %}
                        <div class="list-group-item d-flex justify-content-between align-items-center ps-4">
                            <span>• {{ topic }}</span>
                            <div>
                                {% if session.get('logged_in') %}
                                    <form action="/toggle" method="POST" style="display:inline;">
                                        <input type="hidden" name="topic" value="{{ topic }}">
                                        {% if status == 1 %}
                                            <button type="submit" class="btn btn-sm btn-success">✔ Completed</button>
                                        {% else %}
                                            <button type="submit" class="btn btn-sm btn-outline-danger">✘ Pending</button>
                                        {% endif %}
                                    </form>
                                {% else %}
                                    {% if status == 1 %}
                                        <span class="badge badge-completed rounded-pill">✔ Completed</span>
                                    {% else %}
                                        <span class="badge badge-pending rounded-pill">✘ Pending</span>
                                    {% endif %}
                                {% endif %}
                            </div>
                        </div>
                    {% endfor %}
                {% endfor %}
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Admin Login</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="d-flex align-items-center justify-content-center vh-100 bg-light">
    <div class="card p-4 shadow-sm" style="width: 350px;">
        <h4 class="mb-3 text-center">Admin Login</h4>
        {% with messages = get_flashed_messages() %}
            {% if messages %}
                <div class="alert alert-danger">{{ messages[0] }}</div>
            {% endif %}
        {% endwith %}
        <form method="POST" action="/login">
            <div class="mb-3">
                <label>Password</label>
                <input type="password" name="password" class="form-control" required>
            </div>
            <button type="submit" class="btn btn-primary w-100">Login</button>
        </form>
    </div>
</body>
</html>
"""

@app.route("/")
def home():
    conn = get_db()
    rows = conn.execute("SELECT * FROM progress").fetchall()
    progress_dict = {row["topic_id"]: row["status"] for row in rows}
    
    for ch in CURRICULUM:
        for t in ch["topics"]:
            if t not in progress_dict:
                progress_dict[t] = 0
                conn.execute("INSERT OR IGNORE INTO progress (topic_id, status) VALUES (?, 0)", (t,))
    conn.commit()
    conn.close()

    return render_template_string(HTML_TEMPLATE, student={"student_id": "STU-001"}, curriculum=CURRICULUM, progress=progress_dict)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == "admin123":
            session["logged_in"] = True
            return redirect(url_for("home"))
        flash("Incorrect password!")
    return render_template_string(LOGIN_TEMPLATE)

@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    return redirect(url_for("home"))

@app.route("/toggle", methods=["POST"])
def toggle():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    topic = request.form.get("topic")
    conn = get_db()
    conn.execute("UPDATE progress SET status = CASE WHEN status = 1 THEN 0 ELSE 1 END WHERE topic_id = ?", (topic,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
