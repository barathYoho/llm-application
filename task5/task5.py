import os
import logging
from dotenv import load_dotenv
from google import genai
from google.genai import errors
from google.genai import types
from tenacity import (
    retry,
    wait_exponential,
    stop_after_attempt,
    retry_if_exception,
)
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)

def should_retry(exception):
    if isinstance(exception, errors.APIError):
        return exception.code == 429 or 500 <= exception.code < 600

    return False
def log_retry(retry_state):
    error = retry_state.outcome.exception()
    wait_time = retry_state.next_action.sleep
    print(
        f"Attempt {retry_state.attempt_number} failed "
        f"({error.code}) -> wait {wait_time:.0f} s"
    )

retry_settings = {
    "retry": retry_if_exception(should_retry),
    "wait": wait_exponential(min=1, max=20),
    "stop": stop_after_attempt(5),
    "before_sleep": log_retry,
    "reraise": True,
}
@retry(**retry_settings)
def generate_gemini_response(prompt):

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from .env")
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)
        )
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text

attempt_count = 0

@retry(**retry_settings)
def mock_gemini_call():

    global attempt_count
    attempt_count += 1

    if attempt_count <= 2:
        raise errors.ClientError(
            429,
            {"message": "Too many requests"}
        )
    return "Gemini response generated successfully!"

def test_rate_limit():
    global attempt_count
    attempt_count = 0
    print("\n--- Testing 429 Error ---")
    result = mock_gemini_call()
    print(f"Attempt {attempt_count} succeeded")
    print(result)

def test_no_retry():
    print("\n--- Testing 400 and 401 Errors ---")
    for status_code in [400, 401]:

        global attempt_count
        attempt_count = 0
        @retry(**retry_settings)
        def failed_gemini_call():

            global attempt_count
            attempt_count += 1

            raise errors.ClientError(
                status_code,
                {"message": "Request failed"}
            )
        try:
            failed_gemini_call()

        except errors.APIError:
            print(
                f"HTTP {status_code}: "
                f"Failed after {attempt_count} attempt (No retry)"
            )
def explain_backoff():

    print("\n--- Exponential Backoff and Jitter ---")
    print("1. Exponential backoff increases the waiting time after each failure.")
    print("2. The waiting time increases like 1, 2, 4 and 8 seconds.")
    print("3. Jitter adds a random delay to avoid multiple requests retrying together.")
    print("4. These techniques help handle temporary API rate limits and server errors.")
if __name__ == "__main__":
    test_rate_limit()
    test_no_retry()
    explain_backoff()