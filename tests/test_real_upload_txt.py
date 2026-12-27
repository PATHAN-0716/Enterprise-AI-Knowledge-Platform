from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import rag_service as rag
from backend.app.services.storage_service import UPLOAD_DIR


def test_lifecycle(monkeypatch):
    def files(text):
        return {"file": ("test.txt", text.encode())}

    with TestClient(app) as client:
        old = "Policy: leave\nEffective: 2024-01-01\n\nEmployees receive 18 days of annual leave."
        new = old.replace("2024", "2026").replace("18", "20")
        post = lambda text: client.post("/upload", files=files(text))
        first = post(old).json()["document_id"]
        assert post(old).status_code == 409
        assert post(old + " extra").status_code == 409
        assert post(" ").status_code == 422
        second = post(new).json()["document_id"]
        assert len(list(UPLOAD_DIR.iterdir())) == 2
        assert len(client.get("/documents/").json()["documents"]) == 2
        assert client.get(f"/documents/{first}/text").json()["pages"][0]["text"] == old
        question = "How many days of annual leave do employees receive?"
        assert [c["document_id"] for c in rag.hybrid_search(question)] == [second]
        monkeypatch.setenv("GEMINI_API_KEY", "unused")
        monkeypatch.setattr(rag, "generate_gemini_answer", lambda prompt: new.splitlines()[-1] + " [S1]")
        response = client.post("/chat/", json={"question": question}).json()
        assert response["sources"][0]["effective"] == "2026-01-01"
        assert "20 days" in response["answer"]
        path = f"/documents/{second}"
        assert client.put(path, files=files(" ")).status_code == 422
        assert rag.collection.count() == 2
        replacement = client.put(path, files=files(new.replace("20 days", "21 days")))
        updated = replacement.json()["document_id"]
        assert "21 days" in rag.hybrid_search(question)[0]["text"]
        assert client.delete(path).status_code == 404
        for key in (updated, first):
            assert client.delete(f"/documents/{key}").status_code == 200
        assert not list(UPLOAD_DIR.iterdir())
        assert not rag.load_chunks() and not rag.hybrid_search(question)
