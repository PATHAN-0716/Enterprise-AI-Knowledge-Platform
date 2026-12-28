# Folio - Enterprise AI Knowledge Platform

**Search your documents. See the passage behind the answer.**

Folio is a local document assistant for company policies, manuals, and other reference files. Upload a PDF, Word document, or text file and ask a question in plain English. Folio searches the uploaded library, selects a supporting excerpt, and shows its citation. If the evidence is missing or the request requires a personal record, it responds with **Please contact support**.

[Interviewer submission](submission/) | [Assignment results](reports/assignment-results.md) | [Calibration](reports/calibration.md) | [All evaluations](reports/)

![Folio desktop preview showing the document library and chat](reports/folio-desktop.png)

## What Folio does

| Feature | What it does in practice |
|---|---|
| Searchable library | Upload PDF, DOCX, or TXT files up to 10 MB each. Browse, replace, or delete indexed documents. |
| Persistent indexing | Stores original files and their search index across restarts. New uploads are indexed incrementally, and identical files are rejected. |
| Policy versioning | Retains old revisions for historical questions and uses the newest approved version effective on the requested date. |
| Cited answers | Quotes text from the source and includes the file, section, and page when available. |
| Follow-up questions | Uses up to eight recent questions to resolve simple references to an earlier topic. |
| Support fallback | Declines requests for personal records or unsupported facts. The current answer flow makes zero Gemini calls. |

## Quick start

Install **Git**, **Python 3.12**, and **Node.js 22.12 or later**. Run these commands from PowerShell to clone the project and start the backend.

```powershell
git clone https://github.com/PATHAN-0716/Enterprise-AI-Knowledge-Platform.git
cd Enterprise-AI-Knowledge-Platform
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Leave the backend running. In a second terminal in the same folder, install and start the frontend.

```powershell
npm ci --prefix frontend
npm run dev --prefix frontend -- --host 127.0.0.1
```

| Open | Address |
|---|---|
| Folio | [127.0.0.1:5173](http://127.0.0.1:5173/) |
| Interactive API documentation | [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| Backend health check | [127.0.0.1:8000/health](http://127.0.0.1:8000/health) |

The models download on first use. Allow extra time during the first startup and initial question. After the weights are cached, set `HF_HUB_OFFLINE=1` in the backend shell to use the local cache. On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` for the backend commands.

### Run with Docker

With Docker Desktop or Docker Engine and Compose running, start both services from the repository root.

```bash
docker compose up --build
```

Open [Folio on port 3000](http://127.0.0.1:3000/). The backend still uses port 8000. Compose retains uploads, the Chroma index, and downloaded models. Stop the local servers first if they already use those ports. If the library stays offline, check the backend with `docker compose logs backend` and confirm that its health endpoint responds.

### Try the assignment demo

1. Click **Add documents** and upload the four files in [sample_documents/policies](sample_documents/policies/).
2. Ask for the current paid annual leave allowance. Folio should quote **20 days** from the newer policy. Open the citation to verify the source.
3. Ask for the office timings. Folio should quote **9 AM to 6 PM, Monday through Friday**.
4. Ask how many leave days you personally have left. Folio should return **Please contact support**.

The separate [enterprise fixtures](sample_documents/enterprise/) cover expenses, incidents, research, finance, and other domains. They are used by the broader evaluation.

## How it works

```text
Upload -> extract text -> split into passages -> store text, vectors, and metadata
Question -> check intent and versions -> retrieve -> rerank -> select evidence
Evidence found -> excerpt and citation
Evidence missing -> Please contact support
```

1. **Ingest and index.** The backend extracts text, splits it into passages, and embeds the passages with MiniLM. ChromaDB persists the content, vectors, and document metadata. File hashes detect duplicate uploads.
2. **Retrieve and rerank.** BM25 finds keyword matches while vector search finds passages with similar meaning. Folio combines the rankings and reranks the best candidates with a MiniLM cross-encoder.
3. **Select the answer.** A local extractive QA model looks for the answer within those passages. Folio checks the evidence and returns the original source excerpt without sending it to a generative API.

**Built with** React and Vite for the interface, FastAPI for the service, ChromaDB and BM25 for retrieval, MiniLM models for embeddings, reranking and excerpt selection, pytest for tests, and Docker Compose for local deployment.

### Policy metadata

Add these lines at the top of a policy text file. Use the same `Policy:` identifier across revisions.

```text
Policy: annual-leave
Effective: 2026-01-01
Version: 2
Status: approved
```

`Version:` and `Status:` are optional. Supported statuses are `approved`, `draft`, and `retired`. A plain document without policy metadata still works in the library. The API supports upload, listing, extraction, replacement, and deletion, plus `POST /chat/` for answers, citations, and timings.

## Evaluation and verification

| Evaluation | Result |
|---|---|
| [Original assignment baseline](reports/baseline-live.md) | **9/15 passed.** The leave answer included both policy amounts, and questions without answers reached Gemini. |
| [Final assignment evaluation](reports/assignment-results.md) | **15/15 passed**, including all five unavailable questions. The run made **zero Gemini calls**. |
| [Broader 72-question evaluation](reports/enterprise-extractive.md) | **57/72 passed.** Folio correctly quoted 35 of 50 supported answers and declined all 22 unavailable questions. |
| Automated checks | **24 backend tests passed.** Frontend lint and production build passed. |

The [calibration report](reports/calibration.md) explains how twelve labeled questions produced the original **-3.949** relevance cutoff. A separate local evidence check tests whether the selected passage supports the specific answer. The [evaluation archive](reports/archive.md) preserves earlier attempts and failures.

Run checks from the repository root. The evaluation scripts use synthetic documents and a temporary index, so they leave your uploaded library intact.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install pytest httpx
& $python -m pytest -q
& $python -m scripts.evaluate final
& $python -m scripts.enterprise_benchmark --output .artifacts/evaluation/enterprise
npm run lint --prefix frontend
npm run build --prefix frontend
```

Use a fresh output folder for each broader run. With the frontend running, open the [browser calibration report](http://127.0.0.1:5173/demo-reports/calibration.html) or [browser assignment results](http://127.0.0.1:5173/demo-reports/assignment-results.html) to present the evaluation.

## Repository guide

| Folder | Contents |
|---|---|
| [submission/](submission/) | Interviewer write-up and demo recording location. |
| [backend/](backend/) and [frontend/](frontend/) | API, retrieval and excerpt selection, and web interface. |
| [sample_documents/](sample_documents/) | Four assignment policies and ten broader evaluation fixtures. |
| [reports/](reports/) | Final results, calibration, and consolidated history. |
| [scripts/](scripts/) and [tests/](tests/) | Reproducible evaluations and automated tests. |

## Current limitations

Folio runs as a single backend process for trusted users. It does not include authentication, document-level access controls, or OCR for image-only scans. The local model can miss paraphrases and decline calculations or questions that need multiple passages. The reported scores describe the tested sample documents.
