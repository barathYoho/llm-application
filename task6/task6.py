import os
import asyncio
import time
from dotenv import load_dotenv
from google import genai
from tqdm.asyncio import tqdm
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing from .env")
client = genai.Client(api_key=api_key).aio
MODEL = "gemini-3.5-flash-lite"
semaphore = asyncio.Semaphore(3)
questions = [
    "Explain artificial intelligence in simple words.",
    "What is machine learning?",
    "Explain deep learning with an example.",
    "What is a neural network?",
    "[SIMULATED_FAILURE] Explain async and await.",
    "What is natural language processing?",
    "Explain the difference between AI and ML.",
    "What is a large language model?",
    "Explain Python in simple words.",
    "What is prompt engineering?"
]
async def ask(q):
    if "[SIMULATED_FAILURE]" in q:
        raise Exception("Simulated API failure")
    response = await client.models.generate_content(
        model=MODEL,
        contents=q
    )
    return response.text
async def timed_ask(q, timings):
    start = time.perf_counter()
    try:
        return await ask(q)
    finally:
        timings[q] = time.perf_counter() - start
async def run_sequential():
    print("\n--- Sequential Requests ---")
    timings = {}
    results = []
    start = time.perf_counter()
    for q in questions:
        try:
            await timed_ask(q, timings)
            results.append("Success")
        except Exception as e:
            print(f"\nRequest failed: {q}")
            print(f"Error: {e}")
            results.append("Failed")
    total_time = time.perf_counter() - start
    print(f"Sequential total time: {total_time:.2f} seconds")
    return results, timings, total_time
async def run_parallel():
    print("\n--- Parallel Requests (Limit 3) ---")
    timings = {}
    progress = tqdm(total=len(questions), desc="Gemini requests")
    async def limited_ask(q):
        try:
            async with semaphore:
                return await timed_ask(q, timings)
        finally:
            progress.update(1)
    start = time.perf_counter()

    try:
        results = await asyncio.gather(
            *(limited_ask(q) for q in questions),
            return_exceptions=True
        )
    finally:
        progress.close()

    total_time = time.perf_counter() - start

    statuses = []

    for i, result in enumerate(results):
        if isinstance(result, BaseException):
            print(f"\nRequest failed: {questions[i]}")
            print(f"Error: {result}")
            statuses.append("Failed")
        else:
            statuses.append("Success")

    print(f"Parallel total time: {total_time:.2f} seconds")

    return statuses, timings, total_time

def print_table(title, statuses, timings):
    print(f"\n{title}")
    print("-" * 75)
    print(f"{'Question':<43} {'Status':<12} {'Time':>10}")
    print("-" * 75)

    for q, status in zip(questions, statuses):
        display_question = q.replace("[SIMULATED_FAILURE] ", "")

        if len(display_question) > 40:
            display_question = display_question[:37] + "..."

        duration = timings.get(q, 0)

        print(
            f"{display_question:<43} "
            f"{status:<12} "
            f"{duration:>8.2f} s"
        )

    print("-" * 75)

async def main():
    try:
        seq_status, seq_times, seq_total = await run_sequential()

        par_status, par_times, par_total = await run_parallel()

        print_table("Sequential Results", seq_status, seq_times)
        print_table("Parallel Results", par_status, par_times)

        print("\n--- Performance Comparison ---")
        print(f"Sequential: {seq_total:.2f} seconds")
        print(f"Parallel (limit 3): {par_total:.2f} seconds")

        if seq_total > 0:
            improvement = ((seq_total - par_total) / seq_total) * 100
            print(f"Time saved: {improvement:.2f}%")

        print("\nOne simulated failure was handled without stopping other calls.")

    finally:
        await client.aclose()

if __name__ == "__main__":
    asyncio.run(main())
