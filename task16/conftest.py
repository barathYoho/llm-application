import pytest
import pytest_asyncio
import aiosqlite
from fastapi.testclient import TestClient
from app import (
    app,
    get_db,
    get_settings,
    get_llm_client,
    hash_api_key
)

TEST_API_KEY = "test-user-one-key"
TEST_API_KEY_2 = "test-user-two-key"

class FakeResponse:
    text = "This is a mocked Gemini response."
class FakeModels:
    async def generate_content(self, model, contents):
        return FakeResponse()

class FakeAio:
    def __init__(self):
        self.models = FakeModels()

class FakeLLM:
    def __init__(self):
        self.aio = FakeAio()

@pytest.fixture
def settings():
    class TestSettings:
        api_key = "fake-gemini-key"
        api_key_user1 = TEST_API_KEY
        api_key_user2 = TEST_API_KEY_2
        model = "fake-test-model"
    return TestSettings()

@pytest_asyncio.fixture
async def test_database():
    db = await aiosqlite.connect(":memory:")
    await db.execute("""
        CREATE TABLE api_users (
            username TEXT PRIMARY KEY,
            api_key_hash TEXT UNIQUE NOT NULL,
            request_count INTEGER DEFAULT 0
        )
    """)
    await db.execute("""
        CREATE TABLE sessions (
            session_id TEXT PRIMARY KEY,
            username TEXT NOT NULL
        )
    """)
    await db.execute("""
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            username TEXT,
            user_message TEXT,
            assistant_message TEXT
        )
    """)
    await db.execute(
        "INSERT INTO api_users VALUES (?, ?, ?)",
        ("user1", hash_api_key(TEST_API_KEY), 0)
    )
    await db.execute(
        "INSERT INTO api_users VALUES (?, ?, ?)",
        ("user2", hash_api_key(TEST_API_KEY_2), 0)
    )
    await db.commit()
    yield db
    await db.close()

@pytest.fixture
def client(test_database, settings):
    async def override_get_db():
        yield test_database
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm_client] = lambda: FakeLLM()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def auth_headers():
    return {"x-api-key": TEST_API_KEY}
