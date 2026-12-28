import json
import sqlite3
import tiktoken
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from google import genai
import os

with open("config.json", "r") as file:
    config = json.load(file)
MODEL = config["model"]
CONTEXT_LIMIT = config["context_limit"]
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing.")
client = genai.Client(api_key=api_key)

def count_tokens(messages, model="gpt-4o"):
    encoding = tiktoken.encoding_for_model(model)
    text = ""
    for message in messages:
        text += message.get("role", "") + " "
        text += message.get("content", "") + " "
    return len(encoding.encode(text))
def calculate_cost(input_tokens, output_tokens):
    input_cost = (
        input_tokens / 1_000_000
    ) * config["input_price_per_million"]
    output_cost = (
        output_tokens / 1_000_000
    ) * config["output_price_per_million"]
    return input_cost + output_cost
def create_database():
    connection = sqlite3.connect("usage.db")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            model TEXT,
            estimated_tokens INTEGER,
            input_tokens INTEGER,
            output_tokens INTEGER,
            total_tokens INTEGER,
            cost REAL
        )
    """)
    connection.commit()
    connection.close()

def save_usage(estimated, input_tokens, output_tokens):
    total_tokens = input_tokens + output_tokens
    cost = calculate_cost(input_tokens, output_tokens)
    timestamp = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).isoformat()
    connection = sqlite3.connect("usage.db")

    connection.execute("""
        INSERT INTO usage_logs
        (timestamp, model, estimated_tokens, input_tokens,
         output_tokens, total_tokens, cost)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        timestamp, MODEL, estimated, input_tokens,
        output_tokens, total_tokens, cost
    ))
    connection.commit()
    connection.close()

    return total_tokens, cost

def generate_response(question):
    messages = [
        {"role": "user", "content": question}
    ]
    estimated_tokens = count_tokens(messages)
    print("Estimated input tokens:", estimated_tokens)
    if estimated_tokens > CONTEXT_LIMIT:
        print("Request refused: Context limit exceeded.")
        return
    response = client.models.generate_content(
        model=MODEL,
        contents=question
    )
    usage = response.usage_metadata

    input_tokens = usage.prompt_token_count or 0
    output_tokens = usage.candidates_token_count or 0
    total_tokens, cost = save_usage(
        estimated_tokens,
        input_tokens,
        output_tokens
    )
    print("\nAI Response:")
    print(response.text)
    print("\nToken Usage:")
    print("Estimated input tokens:", estimated_tokens)
    print("Actual input tokens:", input_tokens)
    print("Actual output tokens:", output_tokens)
    print("Actual total tokens:", total_tokens)
    print("Estimated vs actual input difference:",
          abs(estimated_tokens - input_tokens))
    print("\nEstimated API cost: $", round(cost, 6))

if __name__ == "__main__":
    create_database()
    question = input("Enter your question: ")
    generate_response(question)
