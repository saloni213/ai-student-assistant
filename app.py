"""AI Student Assistant - Phase 1: a chatbot that remembers the conversation."""
import os
import sys

import openai
from dotenv import load_dotenv

MODEL = "gpt-6-luna"

SYSTEM_PROMPT = """
You are an AI Student Assistant.
Help students understand their courses, assignments and study topics.
Explain things in simple language.
You cannot read files or calendars yet. Never invent a deadline or course detail.
"""


def main():
    # Read the secret key from the .env file
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        sys.exit("No API key found. Create a .env file (see README.md).")

    client = openai.OpenAI()  # picks up OPENAI_API_KEY automatically
    history = []              # the chatbot's memory for this session

    print("Welcome to AI Student Assistant! Type 'exit' to stop.\n")

    while True:
        question = input("Student: ").strip()
        if question.lower() == "exit":
            print("Goodbye!")
            break
        if not question:
            continue

        history.append({"role": "user", "content": question})

        try:
            # Send the whole conversation, so the model has the context
            response = client.responses.create(
                model=MODEL,
                instructions=SYSTEM_PROMPT,
                input=history,
            )
        except openai.OpenAIError as error:
            print(f"\nSomething went wrong: {error}\n")
            history.pop()  # forget the question that failed
            continue

        answer = response.output_text
        history.append({"role": "assistant", "content": answer})
        print(f"\nAssistant: {answer}\n")


if __name__ == "__main__":
    main()
