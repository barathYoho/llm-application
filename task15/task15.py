import os
import uuid
import hashlib
import secrets
from pathlib import Path
from functools import lru_cache
import aiosqlite
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Request, Header
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env")
app = FastAPI()
DATABASE = "task15.db"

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
        401: "unauthorized",
        403: "forbidden",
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
        self.api_key_user1 = os.getenv("API_KEY_USER1")
        self.api_key_user2 = os.getenv("API_KEY_USER2")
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

def hash_api_key(api_key):
    return hashlib.sha256(api_key.encode()).hexdigest()

async def get_db():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS api_users (
                username TEXT PRIMARY KEY,
                api_key_hash TEXT UNIQUE NOT NULL,
                request_count INTEGER DEFAULT 0
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                username TEXT NOT NULL
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                username TEXT,
                user_message TEXT,
                assistant_message TEXT
            )
            """
        )
        settings = get_settings()
        users = [
            ("user1", settings.api_key_user1),
            ("user2", settings.api_key_user2)
        ]

        for username, api_key in users:
            if api_key:
                await db.execute(
                    """
                    INSERT OR IGNORE INTO api_users
                    (username, api_key_hash)
                    VALUES (?, ?)
                    """,
                    (username, hash_api_key(api_key))
                )
        await db.commit()
        yield db
async def verify_api_key(
    x_api_key: str = Header(default=None, alias="x-api-key"),
    db=Depends(get_db),
    settings=Depends(get_settings)
):
    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="API key missing"
        )
    configured_keys = {
        "user1": settings.api_key_user1,
        "user2": settings.api_key_user2
    }
    matched_user = None
    for username, stored_key in configured_keys.items():
        if stored_key and secrets.compare_digest(x_api_key, stored_key):
            matched_user = username
    if matched_user is None:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )
    key_hash = hash_api_key(x_api_key)
    cursor = await db.execute(
        """
        SELECT username
        FROM api_users
        WHERE api_key_hash = ?
        """,
        (key_hash,)
    )
    user = await cursor.fetchone()
    if user is None:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )
    await db.execute(
        """
        UPDATE api_users
        SET request_count = request_count + 1
        WHERE username = ?
        """,
        (user[0],)
    )
    await db.commit()
    cursor = await db.execute(
        """
        SELECT request_count
        FROM api_users
        WHERE username = ?
        """,
        (user[0],)
    )
    count = await cursor.fetchone()
    return {
        "username": user[0],
        "request_count": count[0]
    }

class ChatRequest(BaseModel):
    message: str
@app.get("/")
async def home():
    return {"message": "Task 15 API is running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/chat")
async def chat(
    request: ChatRequest,
    user=Depends(verify_api_key),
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
        """
        INSERT INTO sessions (session_id, username)
        VALUES (?, ?)
        """,
        (session_id, user["username"])
    )
    await db.execute(
        """
        INSERT INTO messages
        (session_id, username, user_message, assistant_message)
        VALUES (?, ?, ?, ?)
        """,
        (session_id, user["username"], request.message, reply)
    )
    await db.commit()
    return {
        "username": user["username"],
        "session_id": session_id,
        "reply": reply
    }

@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    user=Depends(verify_api_key),
    db=Depends(get_db)
):
    cursor = await db.execute(
        """
        SELECT session_id
        FROM sessions
        WHERE session_id = ? AND username = ?
        """,
        (session_id, user["username"])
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
        WHERE session_id = ? AND username = ?
        """,
        (session_id, user["username"])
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

@app.get("/usage")
async def usage(user=Depends(verify_api_key)):
    return {
        "username": user["username"],
        "request_count": user["request_count"]
    }
