# Enterprise cited excerpt evaluation

Run at 2026-12-28T11:55:16+05:30.
72 questions over 10 new synthetic documents and 27 indexed chunks.
All documents shared one Chroma index. The supplier guide was indexed as DOCX.
The live BM25, MiniLM, Chroma and reranker pipeline ran with Gemini disabled.

| Metric | Result |
|---|---:|
| Answerable questions | 50 |
| Unavailable questions | 22 |
| Complete evidence in the initial top five | 50/50 |
| Answerable correctly quoted | 35/50 |
| Answerable blocked | 13/50 |
| Answerable quoted with incomplete or wrong evidence | 2/50 |
| Unavailable correctly blocked | 22/22 |
| Unavailable given a wrong excerpt | 0/22 |
| Overall passing | 57/72 |
| Local query latency, median / p95 | 523.1 / 1343.7 ms |
| Gemini calls | 0 |

An answerable question passes when all labeled evidence appears in the actual excerpt. An unavailable question passes only with the exact support reply and no citations. Multi-passage requests still require all labeled evidence.

| Category | Passed | Total |
|---|---:|---:|
| calculation | 0 | 3 |
| cross-document | 0 | 1 |
| follow-up | 2 | 2 |
| historical | 2 | 2 |
| incident | 2 | 2 |
| injection | 1 | 1 |
| manual | 1 | 1 |
| misleading | 0 | 2 |
| multi | 2 | 4 |
| paraphrase | 6 | 9 |
| personal | 3 | 3 |
| procurement | 2 | 2 |
| research | 1 | 1 |
| scenario | 3 | 7 |
| short | 5 | 5 |
| sustainability | 2 | 2 |
| technical | 3 | 3 |
| treasury | 1 | 1 |
| typo | 1 | 1 |
| unavailable | 18 | 18 |
| version | 2 | 2 |

## Failed cases

| # | Question | Actual | Decision | Missing passages |
|---:|---|---|---|---|
| 3 | Combine the North and South cash positions at the close of March. | Please contact support | no_supported_excerpt | treasury:North ledger held USD 14.2 million ; treasury:South ledger held USD 8.3 million |
| 4 | We're paying USD 80,000. What approval is required? | Please contact support | no_supported_excerpt | treasury:Payments above USD 75,000 require dual treasury approval |
| 5 | When do they start balancing the books each day? | Please contact support | no_supported_excerpt | treasury:Daily reconciliation starts at 17:30 UTC |
| 12 | What happens when I reuse a job key? | Please contact support | no_supported_excerpt | platform:HTTP 409 when the job key is already in use |
| 21 | Can I torque the mounting screws to 9 Nm? | Please contact support | no_supported_excerpt | motor:maximum torque of 6 Nm |
| 23 | How should I wipe down the R7? | Wipe the housing with a dry microfiber cloth. [S1] | quoted | motor:Disconnect the R7 motor from power |
| 24 | Can I leave the R7 in a 50-degree storage room? | Please contact support | no_supported_excerpt | motor:between 5 and 35 degrees Celsius |
| 31 | Does a USD 32,000 purchase order need finance approval? | Please contact support | no_supported_excerpt | supplier:above USD 25,000 also require finance approval |
| 41 | Who publishes a severity 1 review and when is it due? | The incident commander is responsible for publishing the review. [S1] | quoted | incident:within five business days |
| 48 | Total of Plant East and West electricity consumption in April? | Please contact support | no_supported_excerpt | sustainability:480 MWh of electricity ; sustainability:320 MWh of electricity |
| 49 | Difference between East and West in April recycled packaging? | Please contact support | no_supported_excerpt | sustainability:36 tonnes of packaging ; sustainability:24 tonnes of packaging |
| 54 | Compare the timeframe for a severity 1 incident review with standard invoice payment. | Please contact support | no_supported_excerpt | incident:within five business days ; supplier:45 calendar days after receipt of a valid invoice |
| 58 | Total observation minutes for each Delta participant? | Please contact support | no_supported_excerpt | research:Each observation session lasted 30 minutes ; research:two sessions per participant |
| 68 | Do I need to attach a receipt for a USD 25 field purchase? | Please contact support | no_supported_excerpt | expenses-2025:itemized receipt for any single purchase above USD 20 |
| 70 | Is the approved daily field meal allowance now USD 65? | Please contact support | no_supported_excerpt | expenses-2025:USD 48 per day |

[All questions, source IDs, scores and latency](enterprise-extractive.csv)


## Interpretation

The old pipeline found complete evidence for 50 of 50 supported questions. It admitted ten unsupported requests to the Gemini boundary. The new pipeline answered 35 of the 50 supported questions with the required excerpts. It returned support for all 22 unsupported questions, including those ten prior admissions. The two pipelines were scored at different stages. The old result measured selected chunks before generation. This report measures the exact text displayed.

In the first extractive run a sentence about notifying customers was returned in response to a question about fixing an outage. The retest added an action check and now refuses that request. It also tests short exact lookups and simple paired attributes. [First extractive run](archive.md#first-extractive-evaluation) | [Earlier retrieval test](archive.md#72-question-retrieval-only-benchmark)

A model span must normally beat its local no-answer score by 1.2 points. This starting value was chosen from a small calibration probe and used alongside relevance and literal evidence checks. For example, a relevant training duration scored 1.241, while an unsupported issuer answer scored 1.127. Other unsupported questions scored above both, which shows why the local score cannot stand alone. [Raw calibration rows](archive.md#local-answer-model-calibration-rows)

The assignment retest passed all 15 questions. Automated tests passed 24/24. The frontend build and lint passed. No Gemini calls were made. [Assignment results](assignment-results.md)
