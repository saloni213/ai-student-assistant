import os
import sys

import openai
from dotenv import load_dotenv
# from pdf_reader import add_syllabus
from rag import build_prompt, load_syllabus
from assignments import extract_assignments, list_assignments

# "gemini" = free online tier, "ollama" = free model on your own computer
PROVIDERS = {
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-3.5-flash-lite",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "model": "llama3.2",
    },
}

SYSTEM_PROMPT = """
You are an AI Student Assistant.
Help students understand their courses, assignments and study topics.
Explain things in simple language.
You cannot read calendars yet. Never invent a deadline or course detail.
"""


def main():
    load_dotenv()
    provider = os.getenv("PROVIDER", "gemini")
    if provider not in PROVIDERS:
        sys.exit("PROVIDER must be gemini or ollama.")
    settings = PROVIDERS[provider]

    # Ollama ignores the key, but the library needs some value
    api_key = "ollama" if provider == "ollama" else os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit("No API key found. Check your .env file.")

    client = openai.OpenAI(api_key=api_key, base_url=settings["base_url"])
    history = []  # the chatbot's memory for this session
    # system_prompt = add_syllabus(SYSTEM_PROMPT)
    collection = load_syllabus()
    try:
        extract_assignments(client, settings["model"])
    except (openai.OpenAIError, ValueError, KeyError, TypeError) as error:
        print(f"Could not extract assignments: {error}")

    print("Welcome to AI Student Assistant! Type 'exit' to stop.\n")

    while True:
        question = input("Student: ").strip()
        if question.lower() == "exit":
            print("Goodbye!")
            break
        if not question:
            continue
        
        # if user asks for deadlines, print them and do not ask the model
        if question.lower() == "deadlines":
            print(list_assignments() or "No assignments saved.")
            continue

        history.append({"role": "user", "content": question})
        # Search with the last two questions, so follow-ups like "what time?" work
        recent = [m["content"] for m in history[-3:] if m["role"] == "user"]
        system_prompt = build_prompt(SYSTEM_PROMPT, collection, " ".join(recent))
        
        
        try:
            response = client.chat.completions.create(
                model=settings["model"],
                messages=[{"role": "system", "content": system_prompt}] + history,
            )
        except openai.OpenAIError as error:
            print(f"\nSomething went wrong: {error}\n")
            history.pop()
            continue

        answer = response.choices[0].message.content
        history.append({"role": "assistant", "content": answer})
        print(f"\nAssistant: {answer}\n")


if __name__ == "__main__":
    main()