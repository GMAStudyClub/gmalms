import sqlite3

DB_PATH = "/data/data/com.termux/files/home/gmalms/gma_lms.db"
STREAMS = ["STEAMS-1", "STEAMS-2", "STAMS-1", "STAMS-2"]

SYLLABUS = [
    ("Chapter 1: Introduction to Biology", [
        "1.1 Themes of Biology",
        "1.2 Importance of Biology in Daily Life",
        "1.3 Scientific Method and Tools",
    ]),
    ("Chapter 2: Molecular Biology", [
        "2.1 Structure & Role of DNA/RNA",
        "2.2 Genetic Code",
        "2.3 Protein Synthesis",
        "2.4 Biomolecules and Metabolism",
    ]),
    ("Chapter 3: Transport System in Organisms", [
        "3.1 Transport in Plants",
        "3.2 Transport in Animals",
        "3.3 Heart, Blood Vessels and Blood",
    ]),
    ("Chapter 4: Diseases in Plants and Animals", [
        "4.1 Plant Diseases",
        "4.2 Animal and Human Diseases",
        "4.3 Prevention and Control",
    ]),
    ("Chapter 5: Coordination and Response", [
        "5.1 Nervous Coordination",
        "5.2 Hormonal Coordination",
        "5.3 Sense Organs and Plant Responses",
    ]),
    ("Chapter 6: Biodiversity and Conservation", [
        "6.1 Biodiversity Levels and Importance",
        "6.2 Threats and Conservation Strategies",
    ]),
]

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

inserted = 0
for stream in STREAMS:
    for chapter, lessons in SYLLABUS:
        for lesson in lessons:
            cur.execute(
                """
                INSERT OR IGNORE INTO progress (stream_code, chapter, lesson, done)
                VALUES (?, ?, ?, 0)
                """,
                (stream, chapter, lesson),
            )
            inserted += cur.rowcount

conn.commit()
total_rows = cur.execute("SELECT COUNT(*) FROM progress").fetchone()[0]
conn.close()
print(f"Newly inserted rows: {inserted} | Total rows in progress: {total_rows}")
