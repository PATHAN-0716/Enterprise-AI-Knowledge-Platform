"""Score the cited excerpts produced by the local chat API service."""
import argparse
import csv
import math
import os
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

from scripts.enterprise_cases import CASES

ROOT = Path(__file__).resolve().parents[1]


def clean(text):
    return " ".join(text.casefold().split())


def missing_evidence(rows, expected):
    missing = []
    for item in expected:
        stem, passage = item.split(":", 1)
        if not any(r["document_id"] == stem and clean(passage) in clean(r["text"]) for r in rows):
            missing.append(item)
    return missing


def index_fixtures(rag, tmp):
    from docx import Document

    for path in sorted((ROOT / "sample_documents/enterprise").glob("*.txt")):
        if path.stem == "supplier":
            # Exercise Word heading/paragraph ingestion while retaining a readable source fixture.
            doc = Document()
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                if line.startswith("# "):
                    doc.add_heading(line[2:], level=1)
                elif line.strip():
                    doc.add_paragraph(line)
            docx = Path(tmp) / "supplier.docx"
            doc.save(docx)
            rag.index_document(docx, path.stem, docx.name)
        else:
            rag.index_document(path, path.stem, path.name)


def run(output):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["RAG_DATA_DIR"] = tmp
        os.environ["GEMINI_API_KEY"] = ""
        from backend.app.services import rag_service as rag

        assert rag.CHROMA_DIR.parent == Path(tmp)
        index_fixtures(rag, tmp)
        indexed = {row["id"]: row for row in rag.load_chunks()}
        rag.answer_question("Which endpoint submits an Atlas job?")
        rows = []
        for n, (kind, question, expected, *history) in enumerate(CASES, start=1):
            result = rag.answer_question(question, history=history[0] if history else [])
            request_trace = rag.trace.get()
            searches = request_trace["searches"]
            first = searches[0]["hits"][:5] if searches else []
            candidates = [indexed[hit["id"]] for hit in first]
            quoted = []
            for source in result["sources"]:
                chunk = indexed[source["chunk_id"]]
                excerpt = source["excerpt"]
                assert excerpt in chunk["text"]
                quoted.append({**chunk, "text": excerpt})
            assert not result["gemini_called"]
            if quoted:
                assert result["answer"] == " ".join(
                    f"{source['excerpt']} [{source['source_id']}]" for source in result["sources"]
                )
            missing_top = missing_evidence(candidates, expected)
            missing_quoted = missing_evidence(quoted, expected)
            ok = (bool(quoted) and not missing_quoted) if expected else (
                not quoted and result["answer"] == rag.SUPPORT
            )
            rows.append(dict(
                case=n, category=kind, question=question, expected=" ; ".join(expected) or "Support",
                actual=result["answer"], top5_complete=bool(expected) and not missing_top,
                quoted=bool(quoted), decision=result["reason"], passed=ok,
                logit=result["score"], answer_margin=result["answer_margin"],
                top_sources=" ; ".join(c["id"] for c in candidates),
                selected_sources=" ; ".join(c["id"] for c in quoted),
                missing_quoted=" ; ".join(missing_quoted),
                attempts=len(searches), context=result["context_topic"] or "",
                latency_ms=result["latency_ms"],
            ))
        write_report(output, rows, len(indexed))


def write_report(output, rows, chunk_count):
    positives = [r for r in rows if r["expected"] != "Support"]
    negatives = [r for r in rows if r["expected"] == "Support"]
    timings = sorted(r["latency_ms"] for r in rows if r["attempts"])
    counts = Counter((r["category"], r["passed"]) for r in rows)
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "enterprise-extractive.csv"
    with csv_path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Enterprise cited excerpt evaluation", "",
        f"Run at {datetime.now().astimezone().isoformat(timespec='seconds')}.",
        f"{len(rows)} questions over 10 new synthetic documents and {chunk_count} indexed chunks.",
        "All documents shared one Chroma index. The supplier guide was indexed as DOCX.",
        "The live BM25, MiniLM, Chroma and reranker pipeline ran with Gemini disabled.", "",
        "| Metric | Result |", "|---|---:|",
        f"| Answerable questions | {len(positives)} |",
        f"| Unavailable questions | {len(negatives)} |",
        f"| Complete evidence in the initial top five | {sum(r['top5_complete'] for r in positives)}/{len(positives)} |",
        f"| Answerable correctly quoted | {sum(r['passed'] for r in positives)}/{len(positives)} |",
        f"| Answerable blocked | {sum(not r['quoted'] for r in positives)}/{len(positives)} |",
        f"| Answerable quoted with incomplete or wrong evidence | {sum(r['quoted'] and not r['passed'] for r in positives)}/{len(positives)} |",
        f"| Unavailable correctly blocked | {sum(r['passed'] for r in negatives)}/{len(negatives)} |",
        f"| Unavailable given a wrong excerpt | {sum(r['quoted'] for r in negatives)}/{len(negatives)} |",
        f"| Overall passing | {sum(r['passed'] for r in rows)}/{len(rows)} |",
        f"| Local query latency, median / p95 | {median(timings):.1f} / {timings[math.ceil(.95*len(timings))-1]:.1f} ms |",
        "| Gemini calls | 0 |", "",
        "An answerable question passes when all labeled evidence appears in the actual excerpt. An unavailable question passes only with the exact support reply and no citations. Multi-passage requests still require all labeled evidence.", "",
        "| Category | Passed | Total |", "|---|---:|---:|",
    ]
    for category in sorted({r["category"] for r in rows}):
        passed = counts[category, True]
        lines.append(f"| {category} | {passed} | {passed+counts[category, False]} |")
    lines += ["", "## Failed cases", "", "| # | Question | Actual | Decision | Missing passages |", "|---:|---|---|---|---|"]
    for row in rows:
        if not row["passed"]:
            fields = {k: str(v).replace("|", "&#124;").replace("\n", " ") for k, v in row.items()}
            lines.append("| {case} | {question} | {actual} | {decision} | {missing_quoted} |".format(**fields))
    lines += ["", "[All questions, source IDs, scores and latency](enterprise-extractive.csv)"]
    with (output / "enterprise-extractive.md").open("x", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print("\n".join(lines[:21]), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Directory for the Markdown report and CSV")
    run(parser.parse_args().output)
