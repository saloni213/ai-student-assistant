from datetime import date
from pathlib import Path

import chromadb
import pymupdf


def split_text(text, size=500, overlap=100):
    """Cut text into overlapping pieces, so little is lost at the edges."""
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]


def load_syllabus(path="syllabus.pdf"):
    """Read the PDF, split it, and store the pieces in ChromaDB."""
    if not Path(path).exists():
        print(f"No {path} found.")
        return None

    with pymupdf.open(path) as document:
        text = "\n".join(page.get_text() for page in document)

    if not text.strip():
        print("This PDF has no readable text (it may be a scan).")
        return None

    chunks = split_text(text)
    collection = chromadb.Client().get_or_create_collection("syllabus")
    # ChromaDB turns each chunk into an embedding (a list of numbers)
    collection.add(documents=chunks, ids=[str(i) for i in range(len(chunks))])
    print(f"Loaded {path} as {len(chunks)} chunks.")
    return collection


def build_prompt(system_prompt, collection, search_text, top_k=3):
    """Add only the most relevant chunks to the system prompt."""
    system_prompt += f"\nToday's date is {date.today()}."
    if collection is None:
        return system_prompt

    count = min(top_k, collection.count())
    result = collection.query(query_texts=[search_text], n_results=count)
    excerpts = "\n---\n".join(result["documents"][0])

    return f"""{system_prompt}

Below are excerpts from the student's syllabus (not the whole document).
Answer course questions only from them. If the answer isn't there,
say you couldn't find it.

<excerpts>
{excerpts}
</excerpts>"""