import os
import uuid
from pathlib import Path
from functools import lru_cache
import aiosqlite
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env")
app = FastAPI()
DATABASE = "task14.db"

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_types = {
        404: "not_found",
        413: "message_too_large",
        502: "upstream_error"
    }
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": error_types.get(exc.status_code, "http_error"),
            "detail": exc.detail,
            "request_id": getattr(request.state, "request_id", "unknown")
        }
    )
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "detail": "An unexpected error occurred",
            "request_id": getattr(request.state, "request_id", "unknown")
        }
    )
class Settings:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = "gemini-3.5-flash-lite"
@lru_cache(maxsize=1)
def get_settings():
    return Settings()
@lru_cache(maxsize=1)
def get_llm_client():
    settings = get_settings()
    if not settings.api_key:
        raise ValueError("Gemini API key not found")

    print("Gemini client created")
    return genai.Client(api_key=settings.api_key)


async def get_db():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                user_message TEXT,
                assistant_message TEXT
            )
            """
        )

        await db.commit()
        yield db

class ChatRequest(BaseModel):
    message: str

@app.get("/")
async def home():
    return {"message": "Task 14 API is running"}

@app.post("/chat")
async def chat(
    request: ChatRequest,
    client=Depends(get_llm_client),
    db=Depends(get_db),
    settings=Depends(get_settings)
):
    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )
    if len(request.message) > 2000:
        raise HTTPException(
            status_code=413,
            detail="Message is too long"
        )
    try:
        response = await client.aio.models.generate_content(
            model=settings.model,
            contents=request.message
        )
        reply = response.text or "No response generated"
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Upstream LLM failure"
        )
    session_id = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO sessions (session_id) VALUES (?)",
        (session_id,)
    )
    await db.execute(
        """
        INSERT INTO messages
        (session_id, user_message, assistant_message)
        VALUES (?, ?, ?)
        """,
        (session_id, request.message, reply)
    )
    await db.commit()
    return {
        "session_id": session_id,
        "reply": reply
    }

@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    db=Depends(get_db)
):
    cursor = await db.execute(
        "SELECT session_id FROM sessions WHERE session_id = ?",
        (session_id,)
    )

    session = await cursor.fetchone()
    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )
    cursor = await db.execute(
        """
        SELECT user_message, assistant_message
        FROM messages
        WHERE session_id = ?
        """,
        (session_id,)
    )
    messages = await cursor.fetchall()
    return {
        "session_id": session_id,
        "messages": [
            {
                "user": message[0],
                "assistant": message[1]
            }
            for message in messages
        ]
    }
@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/test-502")
async def test_502():
    raise HTTPException(
        status_code=502,
        detail="Upstream LLM failure"
    )
