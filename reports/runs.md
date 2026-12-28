# Verification log, 26 December 2026

## Before changes

The working tree on main at 48e2c1c already included edits to rag_service.py. The baseline used that working copy in a temporary directory without credentials, private uploads or indexes. Two test modules submitted requests during import. They had no assertions. Isolation kept those uploads away from the user's data.

| Run | Observed result |
|---|---|
| Full baseline pytest | 1 passed, 6 setup errors in 88.65s. Windows denied access to pytest's default temp directory. |
| Explicit unit subset with default temp | 1 passed, 6 setup errors, 2 cache warnings in 0.98s |
| Same seven collected tests with a fresh temp directory | 7 passed in 0.94s |
| [Sandbox evaluation](history/baseline.md) | 0/15. All 15 SDK attempts failed with ConnectError. |
| [Network-enabled baseline](baseline-live.md) | 9/15. All 15 questions reached Gemini. Both leave amounts appeared and five missing answers failed the exact refusal rule. |

## Upgraded version

| Run | Observed result |
|---|---|
| [First upgraded evaluation](history/final.md) | 15/15 with 11 SDK attempts across 10 supported questions, including a retry on the first. |
| Pytest with isolated storage | 16 passed in 41.14s. Repeat 16 passed in 70.23s. |
| [Latest live evaluation](history/final-20261226-145409-061530.md) | 15/15, 10 SDK attempts, zero retries. Two personal requests skipped retrieval. Three unrelated questions scored below threshold. Exit 0. |
| Frontend production build | Passed after UI changes |
| Docker Compose config --quiet | Exit 0 with local Docker configuration access warnings. Containers were not started. |
| Persistence | A separate process reopened the isolated baseline Chroma collection and found its uploaded test text. The API lifecycle test exercised the upgraded index in one process. |

The first three evaluation shell commands reported exit 1 with stderr redirected, despite writing all 15 rows each. The exact cause was not captured. Their reports remain intact. The latest run captured the Python exit status separately and completed successfully. No model failure is counted as a correct supported answer.

The evaluator uses the same four sample files and the same expected phrases each time. The original baseline's scores were recomputed using the same search because its response did not expose scores. The latest report includes the decision returned by the service. Both calibration bounds changed after filtering revisions. The operating threshold was frozen before scoring the upgraded system.

## Secret hygiene

Checked tracked names, ignore behavior, and common credential patterns across five reachable Git revisions. Only a template matched the tracked environment filename check. A historical dependency tree generated broad scanner matches. No obvious provider key or private key signatures were found. Pattern matching cannot certify every binary, secret format or external clone. No credentials are included in these reports.

## Follow-up verification on main

After the UI and memory update, pytest passed 18 tests in 29.32 seconds. Vite build and frontend lint passed. Desktop and 390-pixel layouts were reviewed in Chrome using simulated library metadata. The live conversation below used a temporary index containing all four real sample files and the same history format as the frontend. The 15-question reports above predate this change.

| Question | Topic inherited | Top score | Gemini called | Actual answer |
|---|---|---|---|---|
| What is the business travel policy? | None | 5.8094 | Yes | Business travel requires prior written approval from the department manager. [S1] |
| What receipts are required? | business travel | 5.3796 | Yes | Submit travel expense claims with itemized receipts within 14 days of returning. [S1] |
| Who approves it? | business travel | 5.7684 | Yes | Business travel requires prior written approval from the department manager. [S1] |
| How many leaves do I have left? | None | Skipped | No | Please contact support |


## Final repository check

The final cleaned tree passed 23 pytest tests in 32.19 seconds. Before cleanup, 24 passed, including a standalone upload demo test now covered by the real API tests. The first general upgrade run exposed an assertion that still required verbatim quotes. A later run caught the arithmetic validator rejecting a correct result even after Decimal verified it. I kept the failure notes and changed the checks to accept supported shorthand and computed results. The 15-question live run passed before the final validation, encoding and cleanup fixes. No Gemini credits were spent repeating it.

The local HTTP smoke test started Uvicorn with disposable storage, uploaded all four policies, checked CORS and verified the exact no-call personal reply. Restarting Uvicorn with the same data directory retained all four indexed documents. Vite build and lint passed and the built frontend was served locally. The previous layout screenshots used synthetic metadata. A fresh Docker runtime check remains open. The cached backend image reported a multipart startup error, and Docker Desktop's engine was unavailable during the final retry.

The Git staging check scanned recognized credential patterns and rejected private data paths before staging the submission. The cleanup removed unused starter assets, redundant example tests and route inspection scripts. It moved older evaluation files into history without removing their results. Local backups, virtual environments and private data remain outside Git.
