"""Run against a private copy of the backend. Only synthetic policies enter the index."""
import logging
from contextlib import nullcontext
from types import SimpleNamespace
import os
from datetime import datetime
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from dotenv import load_dotenv
from scripts.cases import CALIBRATION, CASES, SUPPORT

ROOT = Path(__file__).resolve().parents[1]


def evaluate(label, source, output):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    report = output / f"{label}-{stamp}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    print(report)
    logging.disable(logging.CRITICAL)
    if label == "baseline":
        load_dotenv(ROOT / "backend/app/.env")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["RAG_DATA_DIR"] = tmp
        app = Path(tmp) / "backend/app"
        shutil.copytree(source / "backend/app", app, ignore=shutil.ignore_patterns(
            ".*", "__pycache__", "*.json", "*backup*"))
        sys.path.insert(0, tmp)
        from backend.app.services import rag_service as rag
        assert Path(tmp) in Path(rag.__file__).parents
        for i, path in enumerate(sorted((ROOT / "sample_documents/policies").glob("*.txt"))):
            rag.index_document(path, str(i), path.name)
        if label == "calibrate":
            scores = [(q, y, rag.hybrid_search(q)[0]["rerank_score"]) for q, y in CALIBRATION]
            negatives = max(s for _, y, s in scores if not y)
            positives = min(s for _, y, s in scores if y)
            threshold = (negatives + positives) / 2 if negatives < positives else None
            lines = ["# Calibration", "", f"Cutoff {threshold!r}", "",
                     "Question | Evidence | Top raw logit", "---|---|---"]
            lines.extend(f"{q} | {y} | {s}" for q, y, s in scores)
            report.write_text("\n".join(lines), encoding="utf8")
            print("cutoff", threshold, flush=True)
            return
        def provider_spy():
            if label == "baseline":
                from google.genai.models import Models
                return patch.object(Models, "generate_content", autospec=True,
                                    side_effect=Models.generate_content)
            return nullcontext(SimpleNamespace(call_count=0))
        lines = [f"# {label} evaluation", "",
                 "Question | Expected | Actual | Result | Top logit | Gemini attempts | Decision",
                 "---|---|---|---|---|---|---"]
        passed = 0
        for question, expected in CASES:
            with provider_spy() as calls:
                result = {"sources": []}
                try:
                    result = rag.answer_question(question)
                    answer = result["answer"]
                    score = result.get("score")
                    reason = result.get("reason", "baseline")
                    if label.startswith("baseline"):
                        score = rag.hybrid_search(question)[0]["rerank_score"]
                except Exception as err:
                    reason = "exception"
                    answer = f"ERROR {type(err).__name__} {getattr(err, 'code', '')}"
                    score = rag.hybrid_search(question)[0]["rerank_score"]
                if label == "final" and result.get("gemini_called"):
                    raise RuntimeError("Local evaluation reported a provider call.")
                ok = (answer == SUPPORT and not calls.call_count if expected == SUPPORT else
                      expected.lower() in answer.lower() and "18 days" not in answer and bool(result["sources"]))
                passed += ok
                answer = answer.replace("\n", " ").replace("|", "&#124;")
                lines.append(f"{question} | {expected} | {answer} | {'PASS' if ok else 'FAIL'} | {score} | {calls.call_count} | {reason}")
                print(len(lines)-4, ok, calls.call_count, answer.split()[0] if answer.startswith("ERROR") else "", flush=True)
                report.write_text("\n".join(lines + ["", f"{passed}/{len(CASES)} passed."]), encoding="utf8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["baseline", "final", "calibrate"])
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=ROOT / ".artifacts" / "evaluation",
                        help="Directory for timestamped evaluation results")
    args = parser.parse_args()
    evaluate(args.mode, args.source, args.output)
