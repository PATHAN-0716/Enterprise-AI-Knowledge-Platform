# General document evaluation

The experiments use small synthetic files. They test local retrieval and support decisions at low cost. The live hiring benchmark is separate. [Live hiring results](final-20261227-191856-463981.md)

## Calibration

The first 12 questions established a fixed strong cutoff of −3.9486. To test transfer, I measured 25 separate questions across technical authentication documentation, financial reporting, equipment instructions, biology and staff training. A missing June value scored 3.185 while a supported question about sunlight scored −4.284. This overlap showed why one cutoff could not solve both problems. [Original measurements](calibration.md) · [Cross-domain measurements](signals.csv)

I compared a grid of lower score floors (−4 through −9) and cosine floors (0.3 through 0.7 in tenths), preserving the original strong cutoff. I ranked settings by the sum of false negatives and false positives, then favored fewer false positives and tighter floors. The −5.0 and 0.50 pair gave two missed positives and three admitted negatives in this probe. The final code also admits a candidate when every content word matches and cosine reaches 0.50. This exact-term case is a heuristic. It did not receive a separate grid search. Cosine and reranker scores are checked independently. They have different scales. The fixed settings apply across uploads.

The next step checks evidence shape, including coverage of a requested month or the presence of numbers for quantitative questions. The checks catch some obvious gaps and leave some ambiguous cases to Gemini and citation validation. They can still accept a passage that discusses the right subject without the requested detail. The development renewal-date question demonstrates that failure.

## Results

The 20 development questions use three separate files. The 40 held-out questions use four additional files excluded from calibration and development. Both systems used the same offline quote selector and labels. The selector picked a single line using word overlap. It cannot produce comparisons or calculations.

| Metric | Previous dev | Upgraded dev | Previous held-out | Upgraded held-out |
|---|---:|---:|---:|---:|
| Expected phrase and source, or clean refusal | 14/20 | 19/20 | 29/40 | 31/40 |
| Target document in first five candidates | 9/11 | 11/11 | 27/28 | 28/28 |
| Answerable questions sent to support | 3/11 | 0/11 | 5/28 | 3/28 |
| Unavailable questions given an answer | 2/9 | 1/9 | 1/12 | 0/12 |
| Unavailable questions stopped before generator | 7/9 | 8/9 | 11/12 | 12/12 |
| Exact quote matches among returned answers | 10/10 | 12/12 | 24/24 | 25/25 |
| Mean request time including local checks | 43.5 ms | 154.8 ms | 123.8 ms | 136.6 ms |

[Previous development rows](history/dev-previous-20261227-191752.md) · [First upgraded development run](history/dev-upgrade-20261227-191732.md) · [Later development run](history/dev-upgrade-20261227-191916.md) · [Previous held-out rows](hold-previous-20261227-191814.md) · [Upgraded held-out rows](hold-upgrade-20261227-191842.md)

Candidate recall measures presence of the target document and can overstate evidence recall. Correct answers require the expected phrase and the intended source. Exact quote matching checks citation consistency and cannot establish that a quote answers the question. The coverage and latency numbers represent these test runs on a small corpus. Selected arithmetic and paraphrase behavior have deterministic tests. Broad live generation accuracy, multilingual retrieval and the user’s private document examples remain unmeasured. The original Git baseline already has a separate live evaluation on the 15 assignment questions.

## Reproduce

```powershell
python -m scripts.benchmark dev
python -m scripts.benchmark hold
python -m scripts.evaluate final
```

Only the last command uses Gemini. Pass a separate checked-out copy of local checkpoint `a8aaa09` as the second argument to the offline benchmark to compare the previous version. See `scripts/measure.py` for the calibration measurement. The benchmark uses temporary storage. No existing user documents are indexed.

## Files and privacy

- `document_processor.py` keeps DOCX blocks in order. `rag_service.py` groups text by heading and splits it by token count. Older Chroma chunks stay readable. To rebuild affected files, replace them through the UI with a corrected revision or re-import originals into a separate data directory. Keep originals and indexes backed up before altering them.
- `evidence.py` contains local relevance and coverage checks. `policy.py` interprets dates and statuses, guards personal requests, and checks citations and calculation operands. Decimal checks the equation instead of running code from the model.
- The chat response includes decision, durations, score and generation flag. An internal request trace records original and processed questions, candidate IDs, scores, selected IDs and omitted version count. The application does not persist or send the raw trace to the browser. Console logs record decisions and latency without full questions or source text.
- Before submitting, check that Git tracks only the environment template and that upload paths and indexes are ignored. Review the latest live table and use the three-minute script. The recording itself still needs to be made.
