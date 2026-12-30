import os
import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")
client = genai.Client(api_key=API_KEY)
MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = """
You are a helpful assistant.
Remember important information shared by the user.
Use previous conversation details when answering questions.
Give clear and practical explanations.
"""

LAST_N_TURNS = 2
SUMMARY_THRESHOLD = 2000
SYSTEM_TOKEN_BUDGET = 500
HISTORY_TOKEN_BUDGET = 3000
CONTEXT_TOKEN_BUDGET = 2000
OUTPUT_TOKEN_BUDGET = 1000
TOTAL_TOKEN_BUDGET = 6500
CONTEXT_TOKENS = 0

def count_tokens(text):
    if not text:
        return 0
    result = client.models.count_tokens(
        model=MODEL,
        contents=text
    )
    return result.total_tokens

def check_budget(system_tokens, history_tokens, context_tokens, output_tokens):
    print("\nTOKEN BUDGET CHECK")
    print(f"System tokens: {system_tokens} / {SYSTEM_TOKEN_BUDGET}")
    print(f"History tokens: {history_tokens} / {HISTORY_TOKEN_BUDGET}")
    print(f"Context tokens: {context_tokens} / {CONTEXT_TOKEN_BUDGET}")
    print(f"Output tokens: {output_tokens} / {OUTPUT_TOKEN_BUDGET}")
    total = (
        system_tokens
        + history_tokens
        + context_tokens
        + output_tokens
    )
    if system_tokens > SYSTEM_TOKEN_BUDGET:
        raise ValueError("System token budget exceeded")
    if history_tokens > HISTORY_TOKEN_BUDGET:
        raise ValueError("History token budget exceeded")
    if context_tokens > CONTEXT_TOKEN_BUDGET:
        raise ValueError("Context token budget exceeded")
    if output_tokens > OUTPUT_TOKEN_BUDGET:
        raise ValueError("Output token budget exceeded")
    if total > TOTAL_TOKEN_BUDGET:
        raise ValueError("Total token budget exceeded")
    print(f"Budget check passed. Total reserved tokens: {total}")

def generate_with_retry(**kwargs):
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            return client.models.generate_content(**kwargs)

        except Exception as error:
            error_message = str(error).upper()

            temporary_errors = [
                "503",
                "UNAVAILABLE",
                "429",
                "RESOURCE_EXHAUSTED",
                "500",
                "502",
                "504"
            ]

            if not any(code in error_message for code in temporary_errors):
                raise

            if attempt == max_attempts - 1:
                print("Maximum retry attempts reached.")
                raise

            wait_time = 2 ** (attempt + 1)

            print(f"\nTemporary API error: {error}")
            print(f"Retrying in {wait_time} seconds...")
            time.sleep(wait_time)


class Conversation:

    def __init__(self):
        self.messages = []
        self.summary = ""

    def add_message(self, role, content):
        self.messages.append({
            "role": role,
            "content": content
        })

    def serialize_history(self, messages=None, include_summary=True):
        if messages is None:
            messages = self.messages

        history = []

        if include_summary and self.summary:
            history.append(
                "Previous conversation summary:\n" + self.summary
            )

        for message in messages:
            role = message["role"].upper()
            content = message["content"]

            history.append(f"{role}: {content}")

        return "\n\n".join(history)

    def history_token_count(self):
        history_text = self.serialize_history()
        return count_tokens(history_text)

    def system_token_count(self):
        return count_tokens(SYSTEM_PROMPT)

    def get_api_history(self):
        history = []

        if self.summary:
            history.append({
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Important summary of our earlier conversation:\n"
                            + self.summary
                        )
                    }
                ]
            })

        for message in self.messages:
            history.append({
                "role": message["role"],
                "parts": [
                    {
                        "text": message["content"]
                    }
                ]
            })

        return history

    def summarise_oldest(self, old_messages):
        conversation_text = self.serialize_history(
            old_messages,
            include_summary=False
        )

        if self.summary:
            conversation_text = (
                "Previous summary:\n"
                + self.summary
                + "\n\nNew conversation details:\n"
                + conversation_text
            )

        summary_prompt = f"""
Summarise the conversation below in no more than 200 words.

Preserve important facts, especially:
- The user's name
- Order IDs and other identifiers
- Important preferences
- Decisions and unfinished tasks

Do not invent information.
Remove repeated explanations and unnecessary examples.
Keep the summary clear and useful for future questions.

Conversation:
{conversation_text}
"""

        system_tokens = self.system_token_count()
        history_tokens = count_tokens(summary_prompt)

        check_budget(
            system_tokens,
            history_tokens,
            0,
            300
        )

        print("Generating a concise conversation summary...")

        response = generate_with_retry(
            model=MODEL,
            contents=summary_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=300,
                temperature=0.2
            )
        )

        new_summary = response.text

        if not new_summary:
            raise ValueError("The summarisation response was empty")

        self.summary = new_summary.strip()

        print("\nUpdated conversation summary:")
        print(self.summary)

    def trim_history(self):
        current_tokens = self.history_token_count()

        if current_tokens <= SUMMARY_THRESHOLD:
            return

        print("\n" + "=" * 60)
        print("HISTORY TRIMMING REQUIRED")
        print(f"History before trimming: {current_tokens} tokens")

        while current_tokens > SUMMARY_THRESHOLD:

            total_messages = len(self.messages)
            keep_messages = LAST_N_TURNS * 2

            if total_messages <= 2:
                print("Not enough older messages available to summarise.")
                break

            old_count = max(2, total_messages - keep_messages)

            old_count = min(
                old_count,
                total_messages - 2
            )

            old_count -= old_count % 2

            if old_count < 2:
                old_count = 2

            old_messages = self.messages[:old_count]

            self.summarise_oldest(old_messages)

            self.messages = self.messages[old_count:]

            current_tokens = self.history_token_count()

            print(f"History after summarising: {current_tokens} tokens")
            print(
                f"Sliding window kept the latest "
                f"{len(self.messages) // 2} turns."
            )

            if current_tokens <= SUMMARY_THRESHOLD:
                break

        print(f"Current history tokens: {current_tokens}")
        print("=" * 60)

    def ask(self, question, turn_number):
        print("\n" + "=" * 60)
        print(f"CONVERSATION TURN {turn_number}")
        print("=" * 60)

        self.add_message("user", question)

        self.trim_history()

        system_tokens = self.system_token_count()
        history_tokens = self.history_token_count()

        check_budget(
            system_tokens,
            history_tokens,
            CONTEXT_TOKENS,
            OUTPUT_TOKEN_BUDGET
        )

        print(f"\nUser: {question}")

        response = generate_with_retry(
            model=MODEL,
            contents=self.get_api_history(),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=OUTPUT_TOKEN_BUDGET,
                temperature=0.7
            )
        )

        answer = response.text

        if not answer:
            answer = "The model returned an empty response."

        self.add_message("model", answer)

        print(f"\nAssistant: {answer}")

        current_tokens = self.history_token_count()

        print(f"\nHistory tokens after response: {current_tokens}")

        self.trim_history()

        print(f"Current history tokens: {self.history_token_count()}")

    def verify_memory(self):
        print("\n" + "=" * 60)
        print("FINAL MEMORY VERIFICATION")
        print("=" * 60)

        question = """
What is my name and what is my important order ID?
Answer using the information from our earlier conversation.
"""

        self.ask(question, 21)


def main():

    print("=" * 60)
    print("TASK 11 - SLIDING WINDOW, SUMMARY AND BUDGET")
    print("=" * 60)

    conversation = Conversation()

    questions = [
        "My name is Arun and my important order ID is ORD-7842. Remember both details. Explain why Python is useful in technology.",
        "Explain Python variables and data types with practical examples in detail.",
        "Explain conditional statements and loops with examples.",
        "Explain Python functions and why reusable code is important.",
        "Explain lists, tuples, sets and dictionaries with examples.",
        "Explain object-oriented programming in Python.",
        "What are classes and objects? Give a practical example.",
        "Explain inheritance and polymorphism in simple words.",
        "What is exception handling in Python? Explain try and except.",
        "Explain file handling and reading and writing files.",
        "What is NumPy and why is it used in data science?",
        "Explain Pandas DataFrames with a practical example.",
        "What is data cleaning and why is it important?",
        "Explain machine learning with some real-world applications.",
        "What is the difference between supervised and unsupervised learning?",
        "Explain classification and regression with examples.",
        "What is deep learning and how is it different from machine learning?",
        "Explain neural networks in simple words.",
        "What are the applications of artificial intelligence?",
        "Summarise the main topics we discussed in this conversation."
    ]

    for number, question in enumerate(questions, start=1):
        try:
            conversation.ask(question, number)

        except Exception as error:
            print("\nThe conversation turn could not be completed.")
            print(f"Error: {error}")
            print("Stopping the conversation safely.")
            return

    conversation.verify_memory()

    print("\n" + "=" * 60)
    print("TASK 11 COMPLETED")
    print("=" * 60)

    print("\nFinal conversation summary:")
    print(conversation.summary)

    print(
        "\nFinal history token count:",
        conversation.history_token_count()
    )


if __name__ == "__main__":
    main()
