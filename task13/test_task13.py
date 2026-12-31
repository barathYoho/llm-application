from types import SimpleNamespace
import pytest
from httpx import AsyncClient, ASGITransport
from task13 import app, get_llm_client, get_db, get_settings
class FakeClient:

    def __init__(self):
        self.aio = SimpleNamespace(
            models=FakeModels()
        )

class FakeModels:
    async def generate_content(self, model, contents):
        return SimpleNamespace(
            text="Hello! This is a fake response."
        )

class FakeDatabase:
    def __init__(self):
        self.messages = []
    async def execute(self, query, values):
        self.messages.append(values)
    async def commit(self):
        pass

@pytest.mark.asyncio
async def test_chat():
    fake_client = FakeClient()
    fake_db = FakeDatabase()
    app.dependency_overrides[get_llm_client] = lambda: fake_client
    app.dependency_overrides[get_db] = lambda: fake_db
    app.dependency_overrides[get_settings] = lambda: SimpleNamespace(
        model="fake-model"
    )
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/chat",
                json={"message": "Hello"}
            )
            assert response.status_code == 200
            assert response.json()["reply"] == "Hello! This is a fake response."
            assert len(fake_db.messages) == 1
            print("Test passed successfully")
    finally:
        app.dependency_overrides.clear()
