import pytest
from backend.app.services import rag_service as rag
from backend.app.services.policy import PERSONAL, current_chunks, metadata, reference_date, validate_answer
from backend.app.services.evidence import numbers_valid, sufficient, relevant


def test_versions():
    versions = [metadata(f"Policy: guide\nEffective: {year}-01-01\nStatus: {status}\nVersion: {year}")
                for year, status in [(2022, "approved"), (2024, "approved"), (2025, "draft")]]
    assert current_chunks(versions, "2026-01-01") == [versions[1]]
    assert current_chunks(versions, reference_date("rules in 2023?", "2026-01-01")) == versions[:1]
    with pytest.raises(ValueError):
        metadata("Policy: guide\nEffective: 2025-02-31")


def test_short_relevance_and_missing_period():
    row = dict(text="May sales reached 100", cosine=.65, rerank_score=-4.6)
    assert relevant("May sales?", row)
    assert not sufficient("June sales?", [row])
    assert not relevant("Which engine?", dict(row, cosine=.1))


def test_first_person():
    assert not PERSONAL.search("Can I work remotely after completing 30 working days?")
    assert not PERSONAL.search("Tell me about the network policy")
    assert PERSONAL.search("What is the status of my application?")


def test_math_and_paraphrases():
    facts = [{"text": "Batch A contains 12 items."}, {"text": "Batch B contains 8 items."}]
    assert validate_answer("Batch A contains 12 items and batch B contains 8 items. [S1] [S2]", facts) == [0, 1]
    assert validate_answer("Total items 12 + 8 = 20 [S1] [S2]", facts) == [0, 1]
    assert not numbers_valid("12 + 8 = 23", "12 and 8", "")
    assert not numbers_valid("12 / 0 = 2", "12 and 0", "")
    assert not numbers_valid("12 + 9 = 21", "12 and 8", "")


def test_sections():
    pieces = list(rag.sections("# Alpha\n" + "testing " * 450 + "\n# Beta\nNext fact"))
    assert pieces[-1] == ("Beta", "Beta\nNext fact")
    assert len(pieces) > 3
    assert all(len(rag.embedding_model.tokenizer.tokenize(text)) < 256 for _, text in pieces)


def test_outage(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    row = dict(text="Alpha has 9 seats.", rerank_score=6, id="a")
    monkeypatch.setattr(rag, "hybrid_search", lambda q: [row])
    def fail(_):
        raise TimeoutError()
    monkeypatch.setattr(rag, "generate_gemini_answer", fail)
    assert rag.answer_question("Alpha seats?")["reason"] == "provider_error"
