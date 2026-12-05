import os
import sys

try:
    import psycopg2
except ImportError:
    print("psycopg2 မရှိသေးပါ။ 'pip install psycopg2-binary' ကို အရင် run ပါ။")
    sys.exit(1)

db_url = os.environ.get("DATABASE_URL")
if not db_url:
    # .env ဖိုင်ရှိရင် အလိုအလျောက် ဖတ်ယူမည်
    for env_path in [".env", "pg_version/.env"]:
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.strip().startswith("DATABASE_URL="):
                        db_url = line.strip().split("=", 1)[1].strip('"').strip("'")
                        break

if not db_url or "PORT" in db_url:
    print("DATABASE_URL အစစ် မတွေ့သေးပါ။")
    print("ဥပမာ: export DATABASE_URL='postgresql://user:pass@host:5432/dbname'")
    sys.exit(1)

html_dir = os.path.expanduser("~/gmalms/pg_version/myanmar")
lesson_files = [
    ("index.html", "မာတိကာ — ဒွါဒသမတန်း မြန်မာစာ", 1),
    ("part1-speaking.html", "အပိုင်း-၁: အပြောသင်ခန်းစာ", 2),
    ("part2-reading.html", "အပိုင်း-၂: အဖတ်အရွတ်သင်ခန်းစာ", 3),
    ("part3-writing.html", "အပိုင်း-၃: အရေးသင်ခန်းစာ", 4),
]

conn = psycopg2.connect(db_url)
cur = conn.cursor()

# လက်ရှိ PostgreSQL database ထဲက table များကို စစ်ဆေးခြင်း
cur.execute("""
    SELECT table_name FROM information_schema.tables
    WHERE table_schema = 'public';
""")
tables = [r[0] for r in cur.fetchall()]
print("လက်ရှိ PostgreSQL Tables:", tables)

def get_cols(tbl):
    cur.execute("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position;
    """, (tbl,))
    return cur.fetchall()

for t in tables:
    print(f" - {t}: {[c[0] for c in get_cols(t)]}")

# Case A: courses + lessons table ရှိပါက Bio ဘာသာရပ်ပုံစံအတိုင်း ထည့်သွင်းခြင်း
if "courses" in tables and "lessons" in tables:
    course_cols = [c[0] for c in get_cols("courses")]
    lesson_cols = [c[0] for c in get_cols("lessons")]

    cur.execute("SELECT id FROM courses WHERE title ILIKE %s OR title ILIKE %s;", ("%Myanmar%", "%မြန်မာစာ%"))
    row = cur.fetchone()
    if row:
        course_id = row[0]
    else:
        if "grade" in course_cols and "description" in course_cols:
            cur.execute(
                "INSERT INTO courses (title, grade, description) VALUES (%s, %s, %s) RETURNING id;",
                ("Grade 12 Myanmar (ဒွါဒသမတန်း မြန်မာစာ)", "Grade 12", "ဒွါဒသမတန်း မြန်မာစာ ကျောင်းသုံးစာအုပ် (အပြော၊ အဖတ်အရွတ်၊ အရေး)")
            )
        elif "description" in course_cols:
            cur.execute(
                "INSERT INTO courses (title, description) VALUES (%s, %s) RETURNING id;",
                ("Grade 12 Myanmar (ဒွါဒသမတန်း မြန်မာစာ)", "ဒွါဒသမတန်း မြန်မာစာ ကျောင်းသုံးစာအုပ်")
            )
        else:
            cur.execute(
                "INSERT INTO courses (title) VALUES (%s) RETURNING id;",
                ("Grade 12 Myanmar (ဒွါဒသမတန်း မြန်မာစာ)",)
            )
        course_id = cur.fetchone()[0]

    for fname, title, order_num in lesson_files:
        fpath = os.path.join(html_dir, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, "r", encoding="utf-8") as f:
            html_body = f.read()

        cur.execute("SELECT id FROM lessons WHERE course_id = %s AND title = %s;", (course_id, title))
        existing = cur.fetchone()
        if existing:
            cur.execute("UPDATE lessons SET content = %s WHERE id = %s;", (html_body, existing[0]))
        else:
            if "order_num" in lesson_cols:
                cur.execute(
                    "INSERT INTO lessons (course_id, title, content, order_num) VALUES (%s, %s, %s, %s);",
                    (course_id, title, html_body, order_num)
                )
            else:
                cur.execute(
                    "INSERT INTO lessons (course_id, title, content) VALUES (%s, %s, %s);",
                    (course_id, title, html_body)
                )
    conn.commit()
    print(f"Main Admin (courses/lessons) ထဲသို့ Grade 12 Myanmar (course_id={course_id}) အောင်မြင်စွာ ထည့်သွင်းပြီးပါပြီ။")
else:
    print("courses / lessons table နာမည် မတူပါက အပေါ်တွင်ပြထားသော Table & Column စာရင်းကို ပို့ပေးပါ။")

cur.close()
conn.close()
