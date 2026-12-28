from datetime import date
from pathlib import Path

import pymupdf


def add_syllabus(system_prompt, path="syllabus.pdf"):
    """Return the system prompt with the syllabus text added to it."""
    system_prompt += f"\nToday's date is {date.today()}."

    if not Path(path).exists():
        print(f"No {path} found, so I can't answer course questions yet.")
        return system_prompt

    with pymupdf.open(path) as document:
        text = "\n".join(page.get_text() for page in document)

    if not text.strip():
        print("This PDF has no readable text (it may be a scan).")
        return system_prompt

    print(f"Loaded {path} ({len(text)} characters).")
    return f"""{system_prompt}

You can now read the student's syllabus, shown below.
Answer course questions only from it. If the answer isn't there, say so.

<syllabus>
{text}
</syllabus>"""