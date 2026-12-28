"""Offline generation substitute for matched retrieval regressions. No SDK calls."""
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from scripts.general_cases import CAL, DEV, HOLD

def quote(prompt):
    # The stub only sees the shortlisted evidence and question, never expected strings.
    data = json.loads(prompt[prompt.index('{"question":'):])
    terms = set(re.findall(r"\w+", data["question"].lower()))
    lines = [(line, label) for label, body in data["evidence"].items()
             for line in body.splitlines() if line and not line.startswith(("Policy:", "Effective:", "Status:", "Version:"))]
    if not lines:
        return "Please contact support"
    best, label = max(lines, key=lambda item: len(terms & set(re.findall(r"\w+", item[0].lower()))))
    return f"{best} [{label}]"


def run(split, source=None):
    data = {"dev": DEV, "hold": HOLD, "cal": CAL}[split]
    label = "previous" if source else "upgrade"
    report = Path("reports") / f"{split}-{label}-{datetime.now():%Y%m%d-%H%M%S}.md"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["RAG_DATA_DIR"] = tmp
        os.environ["GEMINI_API_KEY"] = "offline"
        if source:
            sys.path.insert(0, str(Path(source).resolve()))
        from backend.app.services import rag_service as rag
        assert rag.CHROMA_DIR.parent == Path(tmp)
        for key, (body, _) in data.items():
            path = Path(tmp, key + ".txt")
            path.write_text(body)
            rag.index_document(path, key, path.name)
        rows = []
        support = "Please contact support"
        with patch.object(rag, "generate_gemini_answer", side_effect=quote) as stub:
            for key, (_, cases) in data.items():
                for q, target, *history in cases:
                    stub.reset_mock()
                    with patch.object(rag, "hybrid_search", wraps=rag.hybrid_search) as search:
                        result = rag.answer_question(q, history=history[0] if history else [])
                    answer = result["answer"]
                    # Re-run first search outside the timed request to measure recall.
                    hits = rag.hybrid_search(search.call_args_list[0].args[0]) if search.called else []
                    hit = any(c["document_id"] == key for c in hits)
                    exact = any(answer == line + " [" + s["source_id"] + "]"
                                for s in result["sources"] for line in s["text"].splitlines())
                    ok = (answer == support and not stub.called if target == "-" else
                          target.lower() in answer.lower() and exact and any(
                              s["filename"] == key + ".txt" for s in result["sources"]))
                    rows.append((q, target, answer, ok, result["score"], result["reason"],
                                 stub.called, hit, exact, result["latency_ms"]))
        positives = [r for r in rows if r[1] != "-"]
        negatives = [r for r in rows if r[1] == "-"]
        answered = [r for r in rows if r[2] != support]
        stats = [f"# {split} {label} | Offline quote stub", "",
                 "Real local retrieval. Zero Gemini calls. The stub cannot reason or compute.",
                 f"- Expected substring and source or clean refusal {sum(r[3] for r in rows)}/{len(rows)}",
                 f"- Target document in first top five {sum(r[7] for r in positives)}/{len(positives)}",
                 f"- False refusals {sum(r[2] == support for r in positives)}/{len(positives)}",
                 f"- False accepts {sum(r[2] != support for r in negatives)}/{len(negatives)}",
                 f"- Correct no-call refusals {sum(r[3] for r in negatives)}/{len(negatives)}",
                 f"- Unnecessary stub calls {sum(r[6] for r in negatives)}/{len(negatives)}",
                 f"- Exact citation matches {sum(r[8] for r in answered)}/{len(answered)}",
                 f"- Mean local request {sum(r[-1] for r in rows)/len(rows):.1f} ms"]
        print(report, *stats[3:], sep="\n")
        lines = stats + ["", "Question | Expected (- means support) | Actual | Pass | Logit | Reason | Stub | Hit | Quote | ms",
                         "---|---|---|---|---|---|---|---|---|---"]
        lines += [" | ".join(map(str, row)) for row in rows]
        with report.open("x", encoding="utf8") as out:
            out.write("\n".join(lines))

if __name__ == "__main__":
    run(*sys.argv[1:])
