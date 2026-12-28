# AI Student Assistant

An AI agent that reads a course syllabus, answers questions about it,
tracks deadlines and adds them to Google Calendar.

## Features

- Chat about your syllabus (RAG with ChromaDB)
- Automatic assignment and exam extraction (SQLite)
- Google Calendar integration using tool calling
- Daily Mac reminders
- Web interface (Streamlit) and terminal version
- Runs on Google Gemini's free tier or locally with Ollama

## Setup

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt

Create a `.env` file:

    PROVIDER=gemini
    GEMINI_API_KEY=your_key_here

For Google Calendar: enable the Calendar API in Google Cloud, create a
Desktop app OAuth client, add yourself as a test user, and save the
downloaded file as `credentials.json` in this folder.

Put your syllabus here as `syllabus.pdf`, or upload it in the web app.

## Run

    streamlit run web.py      # web app
    python app.py             # terminal
    python reminders.py 60    # show deadlines in the next 60 days
    python reminders.py install   # daily reminder (macOS only)

## Limitations

- One course and one user at a time
- Scanned PDFs are not supported
- Extracted dates should be checked against the syllabus
