import os
from functools import lru_cache
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from google import genai
import aiosqlite
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")
app = FastAPI()
DATABASE = "task13.db"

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
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT,
                assistant_message TEXT
            )
            """
        )
        await db.commit()
        yield db

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
class ChatResponse(BaseModel):
    reply: str

@app.get("/")
async def home():
    return {"message": "Task 13 API is running"}

@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    client=Depends(get_llm_client),
    db=Depends(get_db),
    settings=Depends(get_settings)
):
    try:
        response = await client.aio.models.generate_content(
            model=settings.model,
            contents=request.message
        )
        reply = response.text or "No response generated"
        await db.execute(
            "INSERT INTO messages (user_message, assistant_message) VALUES (?, ?)",
            (request.message, reply)
        )
        await db.commit()
        return {"reply": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.get("/health")
async def health():
    return {"status": "healthy"}
