# Evaluation reports

| Report | What it shows |
|---|---|
| [Original assignment baseline](baseline-live.md) | 9 of 15 passed. Shows the conflicting policy answer and the five failed refusals. |
| [Final assignment results](assignment-results.md) | 15 of 15 passed. Expected and actual answers, pass or fail, retrieval scores, and zero Gemini calls. |
| [Calibration](calibration.md) | The original twelve measured retrieval cases and how the local answer check uses a separate score. |
| [Broader evaluation](enterprise-extractive.md) | Exact excerpts for 72 questions. Includes remaining failures and the [full results CSV](enterprise-extractive.csv). |
| [Earlier runs and raw data](archive.md) | One archive containing intermediate evaluations, raw calibration data, and failures from earlier runs. |

The earlier retrieval benchmark measured which passages reached the generation boundary. The final broader evaluation checks the exact excerpt shown to the user. The two scores measure different parts of the system.

The four [assignment policies](../sample_documents/policies/) are used in the 15-question test. The ten [enterprise fixtures](../sample_documents/enterprise/) are used in the 72-question test. That set includes approved and draft versions to test policy selection.
