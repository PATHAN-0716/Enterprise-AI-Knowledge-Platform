import pytest
from backend.app.services import rag_service as rag
from backend.app.services.policy import PERSONAL, current_chunks, metadata, reference_date
from backend.app.services.evidence import relevant
from backend.app.services.extractive import supported, question_parts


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
    assert not supported("June sales?", dict(row=row, excerpt=row["text"], margin=8), 1.2)
    assert not relevant("Which engine?", dict(row, cosine=.1))


def test_first_person():
    assert not PERSONAL.search("Can I work remotely after completing 30 working days?")
    assert not PERSONAL.search("Tell me about the network policy")
    assert PERSONAL.search("What is the status of my application?")


def test_cannot_quote_an_invented_passage():
    row = dict(text="Batch A contains 12 items.", rerank_score=6, cosine=.8)
    assert not supported("How many items in batch A?",
                         dict(row=row, excerpt="Batch A contains 14 items.", margin=15), 1.2)


def test_explicit_action_and_compound():
    text = "Notify customers within 20 minutes of outage confirmation."
    row = dict(text=text, rerank_score=6, cosine=.8)
    assert not supported("How long to fix an outage?", dict(row=row, excerpt=text, margin=8), 1.2)
    assert question_parts("What do red and green signals mean?") == [
        "What do red signals mean?", "What do green signals mean?",
    ]


def test_sections():
    pieces = list(rag.sections("# Alpha\n" + "testing " * 450 + "\n# Beta\nNext fact"))
    assert pieces[-1] == ("Beta", "Beta\nNext fact")
    assert len(pieces) > 3
    assert all(len(rag.embedding_model.tokenizer.tokenize(text)) < 256 for _, text in pieces)


def test_local_answerability(monkeypatch):
    row = dict(text="The motor uses 24 V.", rerank_score=8, cosine=.6, id="a",
               filename="manual.txt", page_number=2)
    monkeypatch.setattr(rag, "hybrid_search", lambda _: [row])
    monkeypatch.setattr(rag, "extract_candidates", lambda *args: [
        dict(row=row, excerpt=row["text"], margin=-5.0)
    ])
    result = rag.answer_question("How long is the motor warranty?")
    assert result["reason"] == "no_supported_excerpt"
    assert result["answer"] == "Please contact support"
    assert not result["sources"] and not result["gemini_called"]


def test_quote_is_verbatim(monkeypatch):
    row = dict(text="The motor uses 24 V.", rerank_score=8, cosine=.6, id="a",
               filename="manual.txt", page_number=2)
    monkeypatch.setattr(rag, "hybrid_search", lambda _: [row])
    monkeypatch.setattr(rag, "extract_candidates", lambda *args: [
        dict(row=row, excerpt=row["text"], margin=8.0)
    ])
    result = rag.answer_question("What voltage does the motor use?")
    assert result["answer"] == "The motor uses 24 V. [S1]"
    assert result["sources"][0]["excerpt"] == row["text"]
    assert result["sources"][0]["page_number"] == 2
    assert result["generation_ms"] == 0 and not result["gemini_called"]
