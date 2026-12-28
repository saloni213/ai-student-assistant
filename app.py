"""AI Student Assistant: an agent that reads a syllabus and uses tools."""
import json
import os
import sys

import openai
from dotenv import load_dotenv

from assignments import extract_assignments, list_assignments
from rag import build_prompt, load_syllabus
from tools import FUNCTIONS, TOOLS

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
Never invent a deadline or course detail.
Use the tools for deadlines and for Google Calendar.
Only add to the calendar when the student asks.
Only say something was added if the tool result says so.
"""


def run_tool(call):
    """Run the tool the model asked for and return the result as text."""
    name = call.function.name
    print(f"  [using tool: {name}]")
    try:
        arguments = json.loads(call.function.arguments or "{}")
        return FUNCTIONS[name](**arguments) or "No results."
    except Exception as error:  # tell the model, don't crash
        return f"The tool failed: {error}"


def run_agent(client, model, system_prompt, history):
    """Let the model use tools until it has a final answer."""
    for _ in range(10):  # a safety limit
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt}] + history,
            tools=TOOLS,
        )
        message = response.choices[0].message
        # Keep the whole message: Gemini needs its extra fields sent back
        history.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:
            return message.content

        for call in message.tool_calls:
            history.append({"role": "tool", "tool_call_id": call.id,
                            "content": run_tool(call)})
    return "I stopped because that took too many steps."


def main():
    load_dotenv()
    provider = os.getenv("PROVIDER", "gemini")
    if provider not in PROVIDERS:
        sys.exit("PROVIDER must be gemini or ollama.")
    settings = PROVIDERS[provider]

    api_key = "ollama" if provider == "ollama" else os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit("No API key found. Check your .env file.")

    client = openai.OpenAI(api_key=api_key, base_url=settings["base_url"])
    history = []
    collection = load_syllabus()

    try:
        extract_assignments(client, settings["model"])
    except (openai.OpenAIError, ValueError, KeyError, TypeError) as error:
        print(f"Could not extract assignments: {error}")

    print("Welcome! Type 'deadlines' to list them, or 'exit' to stop.\n")

    while True:
        question = input("Student: ").strip()
        if question.lower() == "exit":
            print("Goodbye!")
            break
        if not question:
            continue
        if question.lower() == "deadlines":
            print(list_assignments() or "No assignments saved.")
            continue

        start = len(history)  # so we can undo a failed turn
        history.append({"role": "user", "content": question})

        # Syllabus excerpts for this question
        recent = [m["content"] for m in history if m["role"] == "user"][-2:]
        system_prompt = build_prompt(SYSTEM_PROMPT, collection, " ".join(recent))

        try:
            answer = run_agent(client, settings["model"], system_prompt, history)
        except openai.OpenAIError as error:
            print(f"\nSomething went wrong: {error}\n")
            del history[start:]
            continue

        print(f"\nAssistant: {answer}\n")


if __name__ == "__main__":
    main()