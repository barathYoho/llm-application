import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing. Check your .env file.")
client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"


def ask_gemini(prompt, system):
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "system_instruction": system,
            "max_output_tokens": 500,
            "temperature": 0.7
        }
    )
    usage = response.usage_metadata

    return {
        "answer": response.text,
        "model": MODEL_NAME,
        "input_tokens": usage.prompt_token_count,
        "output_tokens": usage.candidates_token_count,
        "total_tokens": usage.total_token_count
    }

questions = [
    "What is machine learning? Explain in simple words.",
    "What are the main differences between AI and deep learning?",
    "Why is Python commonly used in data science?"
]

system_instruction = (
    "You are a helpful AI assistant. "
    "Give clear and simple answers."
)
for index, question in enumerate(questions, start=1):

    print("\n" + "=" * 60)
    print(f"QUESTION {index}: {question}")
    print("=" * 60)
    try:
        result = ask_gemini(question, system_instruction)
        print("\n--- GOOGLE GEMINI ---")
        print("Model:", result["model"])
        print("Answer:", result["answer"])
        print("Input tokens:", result["input_tokens"])
        print("Output tokens:", result["output_tokens"])
        print("Total tokens:", result["total_tokens"])
    except Exception as error:
        print("\nGemini API Error:", error)

