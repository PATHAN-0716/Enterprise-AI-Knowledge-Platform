from fastapi.testclient import TestClient
from backend.app.main import app


def test_invalid_upload():
    with TestClient(app) as client:
        assert client.post("/upload", files={"file": ("test.exe", b"hello")}).status_code == 400
