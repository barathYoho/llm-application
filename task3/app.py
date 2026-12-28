import json
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from google import genai
import os

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing.")
client = genai.Client(api_key=api_key)
app = FastAPI()
MODEL = "gemini-3.5-flash-lite"
@app.get("/")
async def home():
    return FileResponse("index.html")

@app.post("/chat/stream")
async def chat_stream(request: Request):

    data = await request.json()
    question = data.get("message", "")
    if not question.strip():
        return {"error": "Please enter a message."}
    async def generate_response():
        try:
            stream = await client.aio.models.generate_content_stream(
                model=MODEL,
                contents=question
            )

            async for chunk in stream:
                if await request.is_disconnected():
                    print("Client disconnected.")
                    break

                if chunk.text:
                    event = json.dumps({"text": chunk.text})
                    yield f"data: {event}\n\n"

            else:
                yield "data: [DONE]\n\n"
        except asyncio.CancelledError:
            print("Streaming cancelled because client disconnected.")
            raise
        except Exception as error:
            print("Streaming error:", error)
            event = json.dumps({"error": "Unable to generate response."})
            yield f"data: {event}\n\n"
    return StreamingResponse(
        generate_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )