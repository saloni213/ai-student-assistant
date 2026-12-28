# AI Student Assistant

Phase 1: a terminal chatbot that helps students and remembers the conversation.

## Setup (Mac / Linux)

    cd ai-student-assistant
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp env.example .env

## Setup (Windows PowerShell)

    cd ai-student-assistant
    py -m venv venv
    venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy env.example .env

Open `.env` and paste your OpenAI API key. Never share it or commit it.

## Run

    python app.py

## Try

1. What is machine learning?
2. Give me a real-life example of it.  (tests memory)
3. When is my assignment due?  (it should say it doesn't know yet)

## Roadmap

- [x] Phase 1: chatbot
- [ ] Phase 2: read syllabus PDFs
- [ ] Phase 3: search the syllabus (RAG)
- [ ] Phase 4: extract assignments into a database
- [ ] Phase 5: tools and Google Calendar
- [ ] Phase 6: reminders
- [ ] Phase 7: testing and deployment
