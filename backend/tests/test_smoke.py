from fastapi.testclient import TestClient
from app.main import app

def test_health_still_ok():
    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"
