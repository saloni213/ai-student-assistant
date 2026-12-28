import os
from pathlib import Path

import chromadb
import openai
import streamlit as st
from dotenv import load_dotenv

import tools
from app import PROVIDERS, SYSTEM_PROMPT, run_agent
from assignments import connect, extract_assignments
from rag import build_prompt, load_syllabus

load_dotenv()
st.set_page_config(page_title="Student Assistant")
st.title("AI Student Assistant")

provider = os.getenv("PROVIDER", "gemini")
settings = PROVIDERS[provider]
key = "ollama" if provider == "ollama" else os.getenv("GEMINI_API_KEY")
if not key:
    st.error("No API key found. Check your .env file.")
    st.stop()
client = openai.OpenAI(api_key=key, base_url=settings["base_url"])
history = st.session_state.setdefault("history", [])
collection = st.cache_resource(load_syllabus)()


def no_chat_adding(name):
    return "Ask the student to use the button on the Assignments tab."


# In the web app, only a button click can change the calendar
tools.FUNCTIONS["add_to_calendar"] = no_chat_adding

with st.sidebar:
    upload = st.file_uploader("Upload a syllabus", type="pdf")
    if upload and st.button("Use this syllabus"):
        Path("syllabus.pdf").write_bytes(upload.getvalue())
        db = connect()
        with db:
            db.execute("DELETE FROM assignments")
        db.close()
        try:
            chromadb.Client().delete_collection("syllabus")
        except Exception:
            pass  # nothing was loaded yet
        st.cache_resource.clear()
        history.clear()
        st.rerun()

try:
    extract_assignments(client, settings["model"])
except (openai.OpenAIError, ValueError, KeyError, TypeError) as error:
    st.warning(f"Could not extract assignments: {error}")

chat, deadlines = st.tabs(["Chat", "Assignments"])

with deadlines:
    db = connect()
    rows = db.execute("SELECT name, due_date, due_time FROM assignments "
                      "ORDER BY due_date").fetchall()
    db.close()
    if not rows:
        st.info("No assignments yet. Upload a syllabus.")
    for number, (name, day, time) in enumerate(rows):
        left, right = st.columns([3, 1])
        left.write(f"**{name}**  \n{day} {time or ''}")
        if right.button("Add to calendar", key=f"add{number}"):
            try:
                st.success(tools.add_to_calendar(name, ask=lambda _: "y"))
            except Exception as error:
                st.error(f"Calendar error: {error}")

with chat:
    messages = st.container()
    question = st.chat_input("Ask about your course")
    if question:
        start = len(history)
        history.append({"role": "user", "content": question})
        recent = [m["content"] for m in history if m["role"] == "user"][-2:]
        prompt = build_prompt(SYSTEM_PROMPT, collection, " ".join(recent))
        try:
            with st.spinner("Thinking..."):
                run_agent(client, settings["model"], prompt, history)
        except openai.OpenAIError as error:
            del history[start:]
            st.error(f"Something went wrong: {error}")
    for message in history:
        if message["role"] in ("user", "assistant") and message.get("content"):
            messages.chat_message(message["role"]).write(message["content"])