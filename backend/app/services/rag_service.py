
from contextvars import ContextVar
import hashlib
from datetime import date
from threading import RLock
import logging
import re
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

from backend.app.services.document_processor import extract_document
from backend.app.services.evidence import correct_typo
from backend.app.services.extractive import DATE_REFERENCE, extract_candidates, question_parts, supported
from backend.app.services.storage_service import BASE_DIR

from backend.app.services.policy import (
    INJECTION, PERSONAL, SUPPORT, current_chunks, metadata, reference_date, resolve_question,
)

trace = ContextVar("query_trace", default=None)
index_lock = RLock()

# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()
logger = logging.getLogger(__name__)

CHROMA_DIR = BASE_DIR / "chroma_db"


EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

logger.info("Loading embedding model...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

logger.info("Loading reranker model...")
reranker = CrossEncoder(RERANKER_MODEL_NAME)

logger.info("Initializing ChromaDB...")
chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
collection = chroma_client.get_or_create_collection(
    name="document_chunks"
)

splitter = RecursiveCharacterTextSplitter(
    length_function=lambda text: len(embedding_model.tokenizer.tokenize(text)),
    chunk_size=min(190, embedding_model.max_seq_length - 32),
    chunk_overlap=28,
    separators=["\n\n", "\n", ". ", " ", ""],
)


# --------------------------------------------------
# Chunk metadata storage
# --------------------------------------------------

def sections(text):
    """Split at explicit headings first, preserving line breaks and local overlap."""
    heading = ""
    for block in re.split(r"(?m)(^#{1,6} [^\n]+$|^[A-Z][A-Z /&-]{3,70}$|^[^\n:]{2,65}:$)", text):
        if not block.strip():
            continue
        if re.fullmatch(r"#{1,6} .+|[A-Z][A-Z /&-]{3,70}|[^\n:]{2,65}:", block):
            heading = block.strip("# :")[:90]
            continue
        for piece in splitter.split_text(block):
            yield heading, (heading + "\n" if heading else "") + piece


def load_chunks() -> list[dict]:
    # Read vectors' own documents and metadata, including pre-upgrade rows.
    rows = collection.get(include=["documents", "metadatas"])
    return [{"id": key, "text": text, **meta}
            for key, text, meta in zip(rows["ids"], rows["documents"], rows["metadatas"])]


class Conflict(ValueError):
    pass


def index_document(file_path: Path, document_id: str, original_filename: str,
                   replaces: str | None = None) -> dict:
    with index_lock:
        return _index(file_path, document_id, original_filename, replaces)


def _index(file_path, document_id, original_filename, replaces):
    digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
    existing = load_chunks()
    if replaces and not any(c["document_id"] == replaces for c in existing):
        raise LookupError("Document not found.")
    for chunk in existing:
        if chunk.get("sha256") == digest:
            raise Conflict("Identical document already indexed.")
        if "sha256" not in chunk and chunk["chunk_index"] == 0:
            legacy = BASE_DIR / "uploads" / (chunk["document_id"] + Path(chunk["filename"]).suffix.lower())
            if legacy.is_file() and hashlib.sha256(legacy.read_bytes()).hexdigest() == digest:
                raise Conflict("Identical document already indexed.")

    logger.info("Extracting document %s", document_id)

    extracted = extract_document(file_path)
    version = metadata(extracted["pages"][0]["text"]) if extracted["pages"] else {}
    if version and any(c["document_id"] != replaces and
                       all(c.get(k) == version[k] for k in ("policy", "effective")) for c in existing):
        raise Conflict("This policy already has a version for that date.")
    new_chunks = []

    for page in extracted["pages"]:
        page_text = page["text"]

        if not page_text.strip():
            continue

        for heading, piece in sections(page_text):
            chunk_index = len(new_chunks)

            new_chunks.append({
                "id": f"{document_id}-{chunk_index}",
                "text": piece,
                "document_id": document_id,
                "filename": original_filename,
                **version,
                "sha256": digest,
                "section": heading,
                "schema": 2,
                "page_number": page["page_number"] or 0,
                "chunk_index": chunk_index,
            })

    if not new_chunks:
        raise ValueError(
            "No extractable text found. The document may be scanned or empty."
        )

    logger.info("Creating embeddings for %d chunks...", len(new_chunks))

    vectors = embedding_model.encode(
        [chunk["text"] for chunk in new_chunks],
        normalize_embeddings=True,
        show_progress_bar=False,
    ).tolist()

    collection.add(
        ids=[chunk["id"] for chunk in new_chunks],
        documents=[chunk["text"] for chunk in new_chunks],
        embeddings=vectors,
        metadatas=[{k: v for k, v in chunk.items() if k not in ("id", "text")}
                   for chunk in new_chunks],
    )
    if replaces:
        try:
            collection.delete(where={"document_id": replaces})
        except Exception:
            collection.delete(where={"document_id": document_id})
            raise

    logger.info(
        "Indexed %d chunks for %s",
        len(new_chunks),
        document_id,
    )

    return {
        "document_id": document_id,
        "filename": original_filename,
        "chunks_created": len(new_chunks),
        **version,
    }


# --------------------------------------------------
# Hybrid retrieval
# BM25 + vector search + cross-encoder reranking
# --------------------------------------------------

def hybrid_search(question: str, top_k: int = 5) -> list[dict]:
    with index_lock:
        return _search(question, top_k)


def _search(question, top_k):
    start = time.perf_counter()
    logger.info("Starting hybrid search...")

    today = date.today().isoformat()
    as_of = min(today, reference_date(question, today))
    all_rows = load_chunks()
    chunks = current_chunks(all_rows, as_of)
    if trace.get() is not None:
        trace.get().update(as_of=as_of, excluded_versions=len(all_rows)-len(chunks),
                           index_size=len(all_rows))
    chunks = [c for c in chunks if not INJECTION.search(c["text"])]

    if not chunks:
        logger.warning("No chunks found in the chunk registry.")
        return []

    # 1. Keyword retrieval
    tokenized_chunks = [
        re.findall(r"\w+", chunk["text"].lower())
        for chunk in chunks
    ]
    tokenized_question = re.findall(r"\w+", question.lower())

    bm25 = BM25Okapi(tokenized_chunks)
    bm25_scores = bm25.get_scores(tokenized_question)

    bm25_order = sorted(
        range(len(chunks)),
        key=lambda index: bm25_scores[index],
        reverse=True,
    )[:20]

    # 2. Semantic vector retrieval
    query_vector = embedding_model.encode(
        [question],
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0].tolist()

    vector_count = collection.count()

    if vector_count == 0:
        logger.warning("ChromaDB contains no vectors.")
        return []

    vector_results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(vector_count, 20 + vector_count - len(chunks)),
        include=["distances"],
    )

    # Normalized embeddings and Chroma default squared L2 distance.
    cosine = {key: 1 - distance / 2 for key, distance in
              zip(vector_results["ids"][0], vector_results["distances"][0])}
    lexical = {c["id"]: float(score) for c, score in zip(chunks, bm25_scores)}

    # 3. Reciprocal rank fusion
    fused_scores = {}
    chunk_by_id = {
        chunk["id"]: chunk for chunk in chunks
    }

    for rank, index in enumerate(bm25_order, start=1):
        chunk_id = chunks[index]["id"]
        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0) + 1 / (60 + rank)
        )

    allowed = {c["id"] for c in chunks}
    vector_ids = [key for key in vector_results["ids"][0] if key in allowed][:20]

    for rank, chunk_id in enumerate(vector_ids, start=1):
        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0) + 1 / (60 + rank)
        )

    candidate_ids = sorted(
        fused_scores,
        key=fused_scores.get,
        reverse=True,
    )[:20]

    candidates = [
        chunk_by_id[chunk_id]
        for chunk_id in candidate_ids
        if chunk_id in chunk_by_id
    ]

    if not candidates:
        logger.warning("No retrieval candidates found.")
        return []

    # 4. Cross-encoder reranking
    logger.info("Reranking %d candidates...", len(candidates))

    pairs = [
        (question, chunk["text"])
        for chunk in candidates
    ]

    scores = reranker.predict(
        pairs,
        show_progress_bar=False,
    )

    ranked = sorted(
        zip(candidates, scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    results = [
        {**chunk, "rerank_score": float(score), "cosine": cosine.get(chunk["id"], 0),
         "bm25": lexical[chunk["id"]], "rrf": fused_scores[chunk["id"]]}
        for chunk, score in ranked[:top_k]
    ]

    logger.info(
        "Hybrid search finished in %.2f seconds; retrieved %d chunks.",
        time.perf_counter() - start,
        len(results),
    )

    if trace.get() is not None:
        fields = ("id", "document_id", "rerank_score", "cosine", "bm25", "rrf")
        trace.get()["searches"].append({"query": question,
            "hits": [{k: row[k] for k in fields} for row in results]})
    return results


# An extractive span must beat the no-answer option by this margin.
MIN_ANSWER_MARGIN = 1.2


def answer_question(question: str, previous_question: str = "", history: list[str] | None = None) -> dict:
    trace.set({"original": question, "searches": [], "selected": []})
    start = time.perf_counter()
    score = context_topic = answer_margin = None
    extraction_ms = 0.0

    def finish(reason, answer=SUPPORT, sources=None):
        total = round((time.perf_counter() - start) * 1000, 2)
        metrics = dict(reason=reason, score=score, gemini_called=False, latency_ms=total,
                       retrieval_ms=round(max(total - extraction_ms, 0), 2), generation_ms=0,
                       extraction_ms=round(extraction_ms, 2), answer_margin=answer_margin,
                       context_topic=context_topic)
        trace.get().update(metrics)
        logger.info("decision=%s score=%s total_ms=%s", reason, score, total)
        return {"answer": answer, "sources": sources or [], **metrics}

    question = " ".join(question.split())
    if not question:
        raise ValueError("Question cannot be empty.")
    if PERSONAL.search(question):
        return finish("personal")
    if INJECTION.search(question):
        return finish("injection")
    resolved = resolve_question(question, previous_question, history)
    if resolved != question:
        context_topic = resolved.split(":", 1)[0]

    ranked = hybrid_search(resolved)
    if not ranked:
        return finish("empty_index" if not trace.get().get("index_size") else "no_eligible_source")
    score = ranked[0]["rerank_score"]
    identities = {}
    for row in ranked:
        if row.get("policy"):
            key = (row["policy"], row["effective"])
            if identities.setdefault(key, row["document_id"]) != row["document_id"]:
                return finish("version_conflict")

    def extract(query, candidates):
        nonlocal extraction_ms
        started = time.perf_counter()
        matches = extract_candidates(query, candidates)
        extraction_ms += (time.perf_counter() - started) * 1000
        return matches

    candidates = [row for row in ranked if row.get("text")]
    if not candidates:
        return finish("no_supported_excerpt")
    quotes = []
    for part in question_parts(DATE_REFERENCE.sub("", resolved)):
        excerpts = extract(part, candidates)
        best = next((item for item in excerpts if supported(part, item, MIN_ANSWER_MARGIN)), None)
        if not best:
            retry = correct_typo(part, candidates)
            if retry != part and not (INJECTION.search(retry) or PERSONAL.search(retry)):
                extra = extract(retry, candidates)
                best = next((item for item in extra if supported(retry, item, MIN_ANSWER_MARGIN)), None)
        if not best:
            answer_margin = round(excerpts[0]["margin"], 3) if excerpts else None
            return finish("no_supported_excerpt")
        quotes.append(best)

    answer_margin = round(min(item["margin"] for item in quotes), 3)
    trace.get()["selected"] = list(dict.fromkeys(item["row"]["id"] for item in quotes))
    sources = []
    for item in quotes:
        row = item["row"]
        if any(source["chunk_id"] == row["id"] and source["excerpt"] == item["excerpt"] for source in sources):
            continue
        sources.append({"source_id": f"S{len(sources) + 1}", "filename": row["filename"],
                        "page_number": row["page_number"] or None, "chunk_id": row["id"],
                        "section": row.get("section"), "version": row.get("version"),
                        "text": row["text"], "excerpt": item["excerpt"], "effective": row.get("effective")})
    answer = " ".join(f"{source['excerpt']} [{source['source_id']}]" for source in sources)
    return finish("quoted", answer, sources)
