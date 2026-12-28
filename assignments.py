import json
import sqlite3
from datetime import date
from pathlib import Path

import pymupdf

DATABASE = "assignments.db"

EXTRACT_PROMPT = """
Find every assignment, project and exam with a due date in this syllabus.
Reply with only a JSON list, with no other text. Each item looks like:
{"name": "...", "due_date": "YYYY-MM-DD", "due_time": "HH:MM or null",
 "description": "... or null"}
Never guess a date. Leave out items that have no clear date.
"""


def connect():
    db = sqlite3.connect(DATABASE)
    db.execute("""CREATE TABLE IF NOT EXISTS assignments (
        name TEXT, due_date TEXT, due_time TEXT, description TEXT)""")
    return db


def parse_reply(reply):
    """Turn the model's reply into a checked list of assignments."""
    # Keep only the part from [ to ], in case the model adds extra text
    items = json.loads(reply[reply.index("["):reply.rindex("]") + 1])
    rows = []
    for item in items:
        date.fromisoformat(item["due_date"])  # fails if the date is invalid
        rows.append((item["name"], item["due_date"],
                     item.get("due_time"), item.get("description")))
    return rows


def list_assignments():
    db = connect()
    rows = db.execute("SELECT * FROM assignments ORDER BY due_date").fetchall()
    db.close()
    return "\n".join(
        f"- {name}: {day} {time or ''} {note or ''}".rstrip()
        for name, day, time, note in rows)


def extract_assignments(client, model, path="syllabus.pdf"):
    """Fill the database from the PDF, only if it is still empty."""
    if list_assignments() or not Path(path).exists():
        return

    with pymupdf.open(path) as document:
        text = "\n".join(page.get_text() for page in document)

    print("Extracting assignments...")
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": EXTRACT_PROMPT},
                  {"role": "user", "content": text}],
    )
    rows = parse_reply(response.choices[0].message.content)

    db = connect()
    with db:  # saves the changes
        db.executemany("INSERT INTO assignments VALUES (?, ?, ?, ?)", rows)
    db.close()
    print(f"Saved {len(rows)} items.")