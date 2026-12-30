from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from uuid import uuid4
app = FastAPI(
    title="Task 12 - FastAPI Routes and Pydantic Models",
    description="Practice API routes, request validation and middleware",
    version="1.0.0"
)
sessions = {}
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

class ChatResponse(BaseModel):
    session_id: str
    message: str
    reply: str

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response

@app.get("/")
def home():
    return {
        "message": "FastAPI Task 12 is running",
        "docs": "/docs"
    }

@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )
    return {
        "session_id": session_id,
        "messages": sessions[session_id]
    }

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    session_id = str(uuid4())
    validated_request = ChatRequest.model_validate(
        {"message": request.message}
    )
    reply = f"You said: {validated_request.message}"
    sessions[session_id] = [
        {
            "role": "user",
            "content": validated_request.message
        },
        {
            "role": "assistant",
            "content": reply
        }
    ]
    response = ChatResponse.model_validate({
        "session_id": session_id,
        "message": validated_request.message,
        "reply": reply
    })
    response_data = response.model_dump()
    return response_data
@app.exception_handler(422)
async def validation_exception_handler(request: Request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors()
        }
    )
