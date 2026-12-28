# Folio ? Enterprise AI Knowledge Platform

Folio is a document assistant for searching policies, manuals, and internal reference files. Upload a PDF, Word document, or text file, then ask a question. Folio shows an excerpt from the document and cites its source. When it cannot find an answer, it returns **Please contact support**.

[Interviewer submission](submission/) ? [Final assignment results](reports/assignment-results.md) ? [Evaluation reports](reports/)

![Folio desktop interface with document library and chat](reports/folio-desktop.png)

## What Folio does

| Feature | What you can do |
|---|---|
| Document library | Upload, list, replace, and delete PDF, DOCX, and TXT files up to 10 MB each. Original files and the search index persist across restarts. |
| Policy versioning | Keep approved, draft, and retired revisions. Folio uses the newest approved version effective on the requested date. |
| Local, cited answers | Keyword and vector search find relevant passages. A reranker and a local MiniLM model select excerpts with file and page citations where available. |
| Support fallback | Requests for personal records and questions without enough evidence go to support. Folio makes zero Gemini calls. |
| Follow-up questions | The UI sends up to eight recent questions so Folio can use the topic of the conversation when a follow-up is clear. |

## Quick start

Use **Python 3.12**, **Node.js 22.12 or later**, and Git. Run the following from PowerShell.

```powershell
git clone https://github.com/PATHAN-0716/Enterprise-AI-Knowledge-Platform.git
cd Enterprise-AI-Knowledge-Platform
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Leave the backend running. In a second terminal in the repository, run:

```powershell
npm ci --prefix frontend
npm run dev --prefix frontend -- --host 127.0.0.1
```

Open [Folio](http://127.0.0.1:5173/), [API docs](http://127.0.0.1:8000/docs), or [backend health](http://127.0.0.1:8000/health). The first run downloads model weights. Once cached, set `HF_HUB_OFFLINE=1` before starting the backend to use the cache offline. No API key is required. On macOS or Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` in the backend commands.

### Run with Docker

With Docker Desktop running, run `docker compose up --build` from the repository root and open [Folio on port 3000](http://127.0.0.1:3000/). The backend uses port 8000. Stop the local processes before starting Docker if those ports are occupied. The first build and model download take longer. Compose retains uploads, the search index, and the model cache.

### Try the assignment demo

Open **Add documents** in Folio and select the [four sample policies](sample_documents/policies/). The [enterprise fixtures](sample_documents/enterprise/) are a separate ten-document set used by the broader evaluation.

| Ask Folio | Expected behavior |
|---|---|
| How many paid annual leave days do employees get? | Quotes **20 days** from the approved policy. |
| What are the office timings? | Quotes **9 AM to 6 PM, Monday through Friday**. |
| How many leaves do I have left? | Returns **Please contact support**. |

## How it works

```text
Upload ? text extraction ? chunks + metadata ? persistent Chroma index
Question ? policy/version checks ? BM25 + vector search ? rerank
         ? local excerpt selection ? cited quote or Please contact support
```

**Stack** ? React and Vite ? FastAPI ? ChromaDB ? BM25 ? MiniLM embeddings, reranker and extractive QA ? pytest ? Docker

Policy revisions use the same `Policy:` identifier and an ISO `Effective:` date. Optional `Version:` and `Status:` lines follow. New uploads are indexed incrementally and identical files are rejected. The [calibration report](reports/calibration.md) explains the original **?3.949** search cutoff and the separate answer check.

| API | Purpose |
|---|---|
| `POST /upload` | Upload and index a document. |
| `GET /documents/` | List indexed documents and metadata. |
| `GET /documents/{id}/text` | Read extracted text. |
| `PUT /documents/{id}`, `DELETE /documents/{id}` | Replace or remove a document and its indexed content. |
| `POST /chat/` | Ask a question and receive the answer, citations, and timings. |

## Results and tests

The [original assignment baseline](reports/baseline-live.md) passed **9/15**. The [final local run](reports/assignment-results.md) passed **15/15**, with zero Gemini calls. On the [72-question evaluation](reports/enterprise-extractive.md), Folio correctly quoted **35/50** supported answers and declined **22/22** unavailable questions. The report includes every remaining failure.

Run these from the repository root.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install pytest httpx
& $python -m pytest -q
& $python -m scripts.evaluate final
& $python -m scripts.enterprise_benchmark --output .artifacts/evaluation/enterprise
npm run lint --prefix frontend
npm run build --prefix frontend
```

Use a fresh output path for each broader benchmark run. Evaluations use synthetic files and a temporary index. Browser-ready [calibration](http://127.0.0.1:5173/demo-reports/calibration.html) and [assignment results](http://127.0.0.1:5173/demo-reports/assignment-results.html) are available while the frontend is running.

## Repository layout

| Folder | Contents |
|---|---|
| [`submission/`](submission/) | Interviewer write-up and location for the demo recording. |
| [`backend/`](backend/) and [`frontend/`](frontend/) | API, local retrieval, and web interface. |
| [`sample_documents/`](sample_documents/) | Four assignment files and ten broader test fixtures. |
| [`reports/`](reports/) | Final results, calibration, and one consolidated archive. |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Reproducible evaluations and automated tests. |

**Limits.** Folio is a single-process demo for trusted users. It does not include authentication, document-level permissions, or OCR for scanned PDFs. The local model can miss valid paraphrases, calculations, and answers that need several passages. The reported scores describe these test sets.
