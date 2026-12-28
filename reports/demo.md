# Three-minute recording script

Prepare a fresh demo index with the four sample files, start the API and UI, and open the reports in separate tabs. Keep credentials and private documents off screen.

## 0:00–0:25 | The problem
Show the document list. “This assistant answers company policy questions. Here are two versions of annual leave, office timings and travel. The older leave policy grants 18 days. The current version grants 20. My goal was to answer from current evidence and recognize when the documents cannot help.”

## 0:25–0:55 | A supported answer
Ask “How many paid annual leave days do employees get?” Expand S1. “The service compares effective dates before searching. The answer quotes the 2026 policy. Here are the source, score, Gemini indicator and elapsed time.” If the provider is slow, show the saved live result while waiting.

## 0:55–1:25 | Two refusals
Ask “How many leaves do I have left?” and “What is the company pension contribution?” “Both return Please contact support. Personal balances require employee records, so the first question skips search. The second gets a low retrieval score. Neither calls Gemini.”

## 1:25–1:55 | How search works
Show the README architecture. “Chroma stores text and embeddings together. BM25 finds exact terms and MiniLM finds related meanings. Reciprocal rank fusion combines their rankings. A cross-encoder checks question and passage together. Gemini answers from the selected passages. The backend checks citations and verifies the operands and result of simple equations.”

## 1:55–2:25 | Evidence for the cutoff
Show calibration.md. “I tested six relevant and six irrelevant questions separately. The weakest match with evidence scored minus 0.144. The strongest irrelevant match scored minus 7.754. I used the midpoint, minus 3.949. A personal claim still scored above it, which explains the separate intent check.”

## 2:25–3:00 | Results and limits
Show baseline-live.md and final-20261227-191856-463981.md side by side. “The original system passed nine of fifteen. This upgraded run passed fifteen, with zero calls on all five unavailable questions. The final run made ten Gemini calls. The automated tests cover replacement, deletion, duplicates and invalid citations. Before deploying, I would test a larger set of real questions, add access controls and measure false refusals.”
