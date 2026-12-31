from fastapi.testclient import TestClient
from app import app
client = TestClient(app)
API_KEY = "test-user-one-key"
HEADERS = {"x-api-key": API_KEY}

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_missing_api_key(client):
    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"

def test_invalid_api_key(client):
    response = client.post(
        "/chat",
        headers={"x-api-key": "wrong-key"},
        json={"message": "Hello"}
    )
    assert response.status_code == 403
    assert response.json()["error"] == "forbidden"

def test_valid_api_key_and_chat_success(client):
    response = client.post(
        "/chat",
        headers=HEADERS,
        json={"message": "Hello"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "user1"
    assert response.json()["reply"] == "This is a mocked Gemini response."
    assert response.json()["session_id"]
def test_empty_message_validation(client):
    response = client.post(
        "/chat",
        headers=HEADERS,
        json={"message": ""}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Message cannot be empty"

def test_long_message_validation(client):
    response = client.post(
        "/chat",
        headers=HEADERS,
        json={"message": "A" * 2001}
    )
    assert response.status_code == 413
    assert response.json()["error"] == "message_too_large"

def test_session_not_found(client):
    response = client.get(
        "/sessions/unknown-session",
        headers=HEADERS
    )
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"

def test_http_error_handler(client):
    response = client.get(
        "/sessions/missing",
        headers=HEADERS
    )
    data = response.json()
    assert response.status_code == 404
    assert "request_id" in data
    assert data["error"] == "not_found"

def test_usage_counter(client):
    response = client.get("/usage", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["username"] == "user1"
    assert response.json()["request_count"] == 1

from app import get_llm_client
def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Task 16 API is running"

def test_get_session_success(client, auth_headers):
    chat_response = client.post(
        "/chat",
        json={"message": "Hello"},
        headers=auth_headers
    )
    assert chat_response.status_code == 200
    session_id = chat_response.json()["session_id"]
    response = client.get(
        f"/sessions/{session_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["session_id"] == session_id
    assert response.json()["messages"][0]["user"] == "Hello"

def test_llm_failure(client, auth_headers):
    class FailedModels:
        async def generate_content(self, model, contents):
            raise Exception("Gemini API failed")
    class FailedAio:
        models = FailedModels()
    class FailedLLM:
        aio = FailedAio()
    app.dependency_overrides[get_llm_client] = lambda: FailedLLM()
    response = client.post(
        "/chat",
        json={"message": "Hello"},
        headers=auth_headers
    )
    assert response.status_code == 502
    assert response.json()["error"] == "upstream_error"

def test_empty_llm_response(client, auth_headers):
    class EmptyResponse:
        text = None
    class EmptyModels:
        async def generate_content(self, model, contents):
            return EmptyResponse()
    class EmptyAio:
        models = EmptyModels()
    class EmptyLLM:
        aio = EmptyAio()

    app.dependency_overrides[get_llm_client] = lambda: EmptyLLM()
    response = client.post(
        "/chat",
        json={"message": "Hello"},
        headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["reply"] == "No response generated"