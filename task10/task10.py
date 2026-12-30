import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")
client = genai.Client(api_key=API_KEY)
MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = (
    "You are a friendly assistant. "
    "Remember information shared earlier in the conversation "
    "and use it when answering later questions."
)

def prove_stateless():

    print("\n" + "=" * 55)
    print("PART 1 - PROVING THAT THE LLM IS STATELESS")
    print("=" * 55)

    first_response = client.models.generate_content(
        model=MODEL,
        contents="My name is Arun."
    )

    print("\nCALL 1")
    print("User: My name is Arun.")
    print("Assistant:", first_response.text)

    second_response = client.models.generate_content(
        model=MODEL,
        contents="What is my name?"
    )

    print("\nCALL 2")
    print("User: What is my name?")
    print("Assistant:", second_response.text)

    print("\nBoth calls were independent and no history was provided.")


class Conversation:

    def __init__(self, system_prompt=SYSTEM_PROMPT):

        self.messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

    def get_api_history(self):

        history = []

        for message in self.messages:

            if message["role"] == "user":
                history.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=message["content"]
                            )
                        ]
                    )
                )

            elif message["role"] == "assistant":
                history.append(
                    types.Content(
                        role="model",
                        parts=[
                            types.Part.from_text(
                                text=message["content"]
                            )
                        ]
                    )
                )

        return history

    def count_history_tokens(self):

        history_text = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in self.messages
        )

        result = client.models.count_tokens(
            model=MODEL,
            contents=history_text
        )

        return result.total_tokens

    def ask(self, user_message):

        self.messages.append(
            {
                "role": "user",
                "content": user_message
            }
        )

        history = self.get_api_history()

        config = types.GenerateContentConfig(
            system_instruction=self.messages[0]["content"],
            temperature=0.2
        )

        response = client.models.generate_content(
            model=MODEL,
            contents=history,
            config=config
        )

        assistant_message = response.text

        self.messages.append(
            {
                "role": "assistant",
                "content": assistant_message
            }
        )

        token_count = self.count_history_tokens()

        print("\nUser:", user_message)
        print("Assistant:", assistant_message)
        print("Messages in history:", len(self.messages))
        print("History token count:", token_count)

        return assistant_message

    def save(self, filename):

        with open(filename, "w", encoding="utf-8") as file:
            json.dump(
                self.messages,
                file,
                indent=4,
                ensure_ascii=False
            )

        print(f"\nConversation saved to {filename}")

    def load(self, filename):

        with open(filename, "r", encoding="utf-8") as file:
            self.messages = json.load(file)

        print(f"\nConversation loaded from {filename}")
        print("Total messages loaded:", len(self.messages))


def main():

    prove_stateless()

    print("\n" + "=" * 55)
    print("PART 2 - CONVERSATION MEMORY")
    print("=" * 55)

    conversation = Conversation()

    questions = [
        "My name is Arun.",
        "I am learning Python programming.",
        "What is my name?",
        "Which programming language am I learning?",
        "I want to become a machine learning engineer.",
        "Summarize what you know about me."
    ]

    for number, question in enumerate(questions, start=1):

        print(f"\n{'-' * 55}")
        print(f"CONVERSATION TURN {number}")
        print("-" * 55)

        conversation.ask(question)

    print("\n" + "=" * 55)
    print("PART 3 - SAVING CONVERSATION")
    print("=" * 55)

    conversation.save("conversation.json")

    print("\n" + "=" * 55)
    print("PART 4 - LOADING CONVERSATION")
    print("=" * 55)

    loaded_conversation = Conversation()
    loaded_conversation.load("conversation.json")

    print("\nChecking saved conversation memory:")

    loaded_conversation.ask(
        "Based on our previous conversation, what career do I want?"
    )

    loaded_conversation.save("conversation.json")

    print("\nTask 10 completed successfully.")


if __name__ == "__main__":
    main()
