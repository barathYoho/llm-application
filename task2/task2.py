import time
import os
from dotenv import load_dotenv
from google import genai
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing. Check the .env file.")
client = genai.Client(api_key=api_key)
model = "gemini-3.5-flash-lite"
question = "Explain artificial intelligence with five simple real-life examples."
print("\n----- Normal Response -----")
start = time.time()

response = client.models.generate_content(
    model=model,
    contents=question
)
normal_time = time.time() - start
normal_answer = response.text
print(normal_answer)
print("\nNormal response time:", round(normal_time, 2), "seconds")

print("\n----- Streaming Response -----")
start = time.time()
first_token = None
answer_parts = []

try:
    stream = client.models.generate_content_stream(
        model=model,
        contents=question
    )
    for chunk in stream:
        text = chunk.text
        if text:
            if first_token is None:
                first_token = time.time() - start

            answer_parts.append(text)
            print(text, end="", flush=True)
except Exception as error:
    print("\nStreaming stopped:", error)
stream_time = time.time() - start
stream_answer = "".join(answer_parts)
print("\n\n----- Comparison -----")
print("Normal response time:", round(normal_time, 2), "seconds")

if first_token is not None:
    print("First streaming token:", round(first_token, 2), "seconds")
else:
    print("No streaming token received.")
print("Total streaming time:", round(stream_time, 2), "seconds")
if normal_answer == stream_answer:
    print("Both answers are matching.")
else:
    print("Both answers are different or the stream was interrupted.")

print("\n----- Token Usage -----")
usage = response.usage_metadata
print("Input tokens:", usage.prompt_token_count)
print("Output tokens:", usage.candidates_token_count)
print("Total tokens:", usage.total_token_count)
