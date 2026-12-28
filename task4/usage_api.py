import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import FastAPI
app = FastAPI()
DATABASE = "usage.db"
@app.get("/usage")
def get_usage():

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date().isoformat()

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    result = connection.execute("""
        SELECT
            COUNT(*) AS total_requests,
            COALESCE(SUM(input_tokens), 0) AS input_tokens,
            COALESCE(SUM(output_tokens), 0) AS output_tokens,
            COALESCE(SUM(total_tokens), 0) AS total_tokens,
            COALESCE(SUM(cost), 0) AS total_cost
        FROM usage_logs
        WHERE substr(timestamp, 1, 10) = ?
    """, (today,)).fetchone()
    connection.close()

    return {
        "date": today,
        "total_requests": result["total_requests"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "total_tokens": result["total_tokens"],
        "total_cost_usd": round(result["total_cost"], 6)
    }
