import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from task4 import (
    client,
    config,
    MODEL,
    count_tokens,
    save_usage
)
app = FastAPI()
class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
def chat(request: ChatRequest):
    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date().isoformat()

    connection = sqlite3.connect("usage.db")
    result = connection.execute("""
        SELECT COALESCE(SUM(cost), 0)
        FROM usage_logs
        WHERE substr(timestamp, 1, 10) = ?
    """, (today,)).fetchone()
    connection.close()
    today_cost = result[0]
    daily_budget = config["daily_budget_usd"]
    if today_cost >= daily_budget:
        raise HTTPException(
            status_code=429,
            detail="Daily API budget exceeded."
        )

    messages = [
        {"role": "user", "content": request.message}
    ]
    estimated_tokens = count_tokens(messages)
    if estimated_tokens > config["context_limit"]:
        raise HTTPException(
            status_code=400,
            detail="Context limit exceeded."
        )

    response = client.models.generate_content(
        model=MODEL,
        contents=request.message
    )
    usage = response.usage_metadata
    input_tokens = usage.prompt_token_count or 0
    output_tokens = usage.candidates_token_count or 0
    total_tokens, cost = save_usage(
        estimated_tokens,
        input_tokens,
        output_tokens
    )
    return {
        "response": response.text,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "cost_usd": round(cost, 6)
    }
