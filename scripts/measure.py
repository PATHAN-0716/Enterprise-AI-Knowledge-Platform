"""Measure independent retrieval signals on calibration fixtures without Gemini."""
import os
import tempfile
from pathlib import Path
from scripts.general_cases import CAL

def run():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["RAG_DATA_DIR"] = tmp
        from backend.app.services import rag_service as r
        for key, (body, _) in CAL.items():
            path = Path(tmp, key + ".txt")
            path.write_text(body)
            r.index_document(path, key, path.name)
        output = Path(".artifacts/evaluation/signals.csv")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf8") as f:
            print("question,expected,found,logit,cosine", file=f)
            for key, (_, cases) in CAL.items():
                for q, expected in cases:
                    row = r.hybrid_search(q)[0]
                    v = r.embedding_model.encode([q], normalize_embeddings=True)[0]
                    vec = r.collection.get(ids=[row["id"]], include=["embeddings"])["embeddings"][0]
                    print(q, expected, row["document_id"], round(row["rerank_score"],3),
                          round(float(v @ vec),3), sep=",", file=f)

if __name__ == "__main__":
    run()
