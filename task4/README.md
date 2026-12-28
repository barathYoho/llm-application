# Task 4 – Token Counting and Cost Tracking

## Objective
To count input tokens, estimate API costs, track actual token usage, store usage records in SQLite, and prevent API requests when the daily budget is exceeded.

## Technologies Used
- Python 3.13
- Google Gemini SDK
- tiktoken
- FastAPI
- SQLite
- JSON configuration
- python-dotenv

## Project Files
- `task4.py` – Token counting, Gemini API calls, cost calculation and usage logging.
- `usage_api.py` – API endpoint to retrieve daily usage.
- `budget_api.py` – API endpoint with daily budget protection.
- `config.json` – Model, pricing, context limit and daily budget settings.
- `.gitignore` – Excludes environment files and database files.

## Implementation

### 1. Token Counting
Used `tiktoken` to estimate input tokens before sending a request.

The GPT-4o tokenizer is used as an approximation because Gemini uses a different tokenizer.

### 2. Actual Token Usage
Gemini usage metadata provides:
- `prompt_token_count` – Input tokens.
- `candidates_token_count` – Output tokens.

### 3. Cost Calculation
Calculated estimated API cost using configurable input and output prices per million tokens.

The configured prices are used for learning and cost estimation, not as a verified billing statement.

### 4. SQLite Usage Logging
Each successful API request stores:
- Timestamp
- Model name
- Estimated tokens
- Actual input tokens
- Actual output tokens
- Total tokens
- Estimated cost

### 5. Daily Usage API
Created `GET /usage` to retrieve daily request count, token usage and estimated cost.

### 6. Daily Budget Protection
Created `POST /chat` to check the daily spending limit before making an API request.

When the existing daily spending reaches or exceeds the configured budget, the API returns HTTP 429.

## Test Results

### Token Counting Test
- Estimated input tokens: 12
- Actual input tokens: 11
- Actual output tokens: 458
- Total tokens: 469
- Estimated cost: $0.001148

### Usage API Test
- HTTP status: 200 OK
- Total requests: 1
- Input tokens: 11
- Output tokens: 458
- Total tokens: 469
- Estimated cost: $0.001148

### Chat API Test
- HTTP status: 200 OK
- Input tokens: 8
- Output tokens: 359
- Total tokens: 367
- Estimated cost: $0.000900

### Daily Budget Test
Temporarily changed the daily budget to $0.001.

- HTTP status: 429 Too Many Requests
- Response: `Daily API budget exceeded.`

After testing, restored the daily budget to $1.00.

## Note About SDK
The original assignment refers to OpenAI usage fields. Google Gemini was used instead because OpenAI API credits were unavailable.

Gemini's equivalent usage metadata fields were used for actual token tracking.

## Conclusion
Successfully implemented token estimation, actual usage tracking, cost calculation, SQLite logging, a daily usage endpoint and daily budget protection using FastAPI and Gemini.
