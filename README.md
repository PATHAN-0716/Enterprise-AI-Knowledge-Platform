# Enterprise AI Knowledge Platform

A FastAPI and React document assistant by Pathan Adilsha Khan. The assignment uses four synthetic HR policies. Answers cite the passages that support them. Missing evidence and personal requests return exactly `Please contact support`.

[Live baseline](reports/baseline-live.md) · [Final evaluation](reports/final-20261227-191856-463981.md) · [General evaluation](reports/general-evaluation.md) ? [Run history](reports/runs.md) · [Engineering summary](reports/summary.md) · [Demo script](reports/demo.md) · [Interview notes](reports/interview.md)

## Run locally

Use Python 3.12, Node 22 and a Gemini API key. Run PowerShell from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --port 8000
```

Before starting the server, set GEMINI_API_KEY through your local secret manager or an ignored backend/app/.env file. GEMINI_MODEL overrides the existing gemini-3.5-flash-lite default. Never put credentials in the frontend. First startup downloads both local models. After caching, HF_HUB_OFFLINE=1 allows retrieval without model downloads. Answer generation still needs network access and may incur charges.

In another terminal run `npm ci --prefix frontend` then `npm run dev --prefix frontend`. Visit http://localhost:5173 or http://localhost:8000/docs. Alternatively, configure the backend environment file and run `docker compose up --build` for http://localhost:3000. Compose mounts backend/uploads and backend/chroma_db. Use a single backend worker.

Upload all four TXT files in [sample_documents/policies](sample_documents/policies) together with Add documents in the Folio sidebar or run this PowerShell loop with the backend running.

```powershell
Get-ChildItem sample_documents/policies/*.txt | ForEach-Object {
    curl.exe -sS -F "file=@$($_.FullName)" http://localhost:8000/upload
}
```

Ask "How many paid annual leave days do employees get?" and expand S1. Then try "How many leaves do I have left?" and check the Gemini indicator. The evaluator creates its own temporary index and never seeds your running application.

## Using Folio

Open a filename to replace or delete it. Use Add documents for new versions. Ask a suggested question or type your own. Enter sends and Shift+Enter adds a line. Expand the citation to read the evidence. The score is a relevance signal, not a confidence percentage.

[Desktop layout preview](reports/folio-desktop.png) uses sample document metadata for the layout check.

## Architecture

1. React sends PDF, DOCX or TXT uploads up to 10 MB to POST /upload. The storage service writes a UUID filename. SHA-256 detects identical bytes even after renaming. The existing processor extracts page text and DOCX tables.
2. A versioned policy starts with two lines, for example `Policy: annual-leave` then `Effective: 2026-01-01`. Use the same slug on each revision. Optional Version and Status lines follow the date. Status can be approved, draft or retired. The splitter preserves headings and uses up to 190 MiniLM tokens per text block, with 28 tokens of overlap. MiniLM embeds only new chunks. Persistent Chroma stores text, embeddings, filename, document ID, digest, page and version together.
3. POST /chat/ accepts question and optional history, an oldest-first array of up to eight recent questions. The older previous_question field still works. Personal and instruction-manipulation patterns stop early. A short follow-up can borrow a recent subject from the conversation. The UI shows the inherited topic. New chat and page refresh clear the browser conversation. The server stores no conversation history.
4. The newest approved version at or before the requested date enters retrieval. Without a date, the server uses today. A year-only reference means the end of that year. Untagged documents remain eligible. BM25 uses the same Chroma rows as vector search. Reciprocal rank fusion sums 1/(60 + rank) across both lists. The MS MARCO MiniLM cross-encoder reranks up to 20 candidates and returns up to five passages for generation. One bounded retry can recover an unfamiliar phrasing.
5. The service checks both relevance and evidence coverage before Gemini. A strong reranker score can pass the relevance check. A weaker score needs supporting semantic similarity or matching terms. Gemini can quote, paraphrase or show a basic calculation. The server validates citations, term overlap, numerical evidence and arithmetic before returning the answer. The API reports the decision, score, whether Gemini was called, and separate retrieval and generation times.
6. GET /documents/ lists versions. GET /documents/{id}/text extracts the original. PUT /documents/{id} takes multipart field file and returns a **new ID** after successful replacement. Use POST to retain older revisions. DELETE /documents/{id} removes vectors and the original. Removing the latest revision makes its predecessor eligible again. Duplicate bytes or a conflicting policy/date return 409.

Old Chroma rows remain readable. The old chunks.json is no longer read or mounted. Preserve it as a backup. Inspect existing indexes for orphaned rows from previous failed writes. Legacy rows have no policy metadata until reindexed with headers. RAG_DATA_DIR can redirect uploads and Chroma when set before startup.

## Evaluation and threshold selection

Run from the root with the virtual environment active.

```powershell
python -m pytest -q
python -m scripts.benchmark dev
python -m scripts.benchmark hold
python -m scripts.evaluate final
npm run build --prefix frontend
```

The [original experiment](reports/calibration.md) used six relevant and six irrelevant prompts separate from the 15 scored questions. Higher raw cross-encoder logits indicate stronger matches. They are unbounded, so a negative value can be relevant. The weakest positive was -0.143691 and the strongest negative was -7.753517. Their midpoint **-3.948604077100754** gives equal margin to the two observations. Equality passes. The [post-filter check](reports/history/calibrate-20261226-145300-758338.md) yielded a different midpoint of -5.094. The frozen cutoff still separated every calibration case. The cross-domain experiment shows overlapping scores and documents the secondary relevance and coverage checks. [General evaluation and methodology](reports/general-evaluation.md)

The script saves timestamped Markdown tables. Gemini attempts count actual SDK calls including retries. None in the score column means retrieval was skipped. Answerable questions require a case-insensitive expected phrase, a cited source and no obsolete 18-day answer. Unavailable questions require exact support text and zero attempts. The SDK wrapper calls the real provider. To compare a preserved old source tree, use `python -m scripts.evaluate baseline --source PATH_TO_OLD_REPO`.

## Limits

This is a single-process demo for trusted uploaders. It lacks authentication, tenant isolation, OCR and transactional recovery across files and Chroma. BM25 rebuilds per request and the process lock serializes searches and writes. A crash during replacement can leave extra rows. Headers are supplied by uploaders. Explicit historical dates and year references work for dated, approved revisions. Comparing two historical points in one request is limited. Personal record lookup is unavailable. Pattern checks can miss attacks or reject benign phrasing. Citation and arithmetic checks can reject correct paraphrases and can miss an unsupported claim. Only send documents approved for processing by Gemini. The small synthetic benchmark does not estimate production accuracy.

## License

No license has been specified. Contact [Pathan Adilsha Khan](https://github.com/PATHAN-0716) before redistribution.
