"""Local answer evaluation and an offline adapter for older generation-based revisions."""
import json
import os
import re
import sys
import tempfile
from contextlib import nullcontext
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
    report = Path(".artifacts/evaluation") / f"{split}-{label}-{datetime.now():%Y%m%d-%H%M%S}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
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
        legacy = hasattr(rag, "generate_gemini_answer")
        generator = patch.object(rag, "generate_gemini_answer", side_effect=quote) if legacy else nullcontext()
        with generator as stub:
            for key, (_, cases) in data.items():
                for q, target, *history in cases:
                    if stub is not None:
                        stub.reset_mock()
                    with patch.object(rag, "hybrid_search", wraps=rag.hybrid_search) as search:
                        result = rag.answer_question(q, history=history[0] if history else [])
                    answer = result["answer"]
                    # Re-run first search outside the timed request to measure recall.
                    hits = rag.hybrid_search(search.call_args_list[0].args[0]) if search.called else []
                    hit = any(c["document_id"] == key for c in hits)
                    exact = any(answer == excerpt + " [" + s["source_id"] + "]" and excerpt in s["text"]
                                for s in result["sources"]
                                for excerpt in ([s["excerpt"]] if "excerpt" in s else s["text"].splitlines()))
                    called = bool(stub and stub.called)
                    ok = (answer == support and not called if target == "-" else
                          target.lower() in answer.lower() and exact and any(
                              s["filename"] == key + ".txt" for s in result["sources"]))
                    rows.append((q, target, answer, ok, result["score"], result["reason"],
                                 called, hit, exact, result["latency_ms"]))
        positives = [r for r in rows if r[1] != "-"]
        negatives = [r for r in rows if r[1] == "-"]
        answered = [r for r in rows if r[2] != support]
        mode = "Offline quote stub" if legacy else "Local excerpt selection"
        stats = [f"# {split} {label} | {mode}", "",
                 "Real local retrieval. Zero Gemini calls.",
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
