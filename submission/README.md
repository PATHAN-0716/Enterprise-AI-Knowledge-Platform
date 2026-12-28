# Interviewer submission

repo link:https://github.com/PATHAN-0716/Enterprise-AI-Knowledge-Platform
- **Candidate**  Pathan Adilsha Khan
- **Demo recording loom link** -https://www.loom.com/share/79bd36d2e13946e69b93d9929f5ba38a

[Run the application](../README.md#quick-start) ? [Final assignment results](../reports/assignment-results.md) ? [Calibration](../reports/calibration.md) ? [Broader test](../reports/enterprise-extractive.md)

## What changed

| Before | Now |
|---|---|
| One leave question could return both 18 and 20 days. | Folio returns the latest approved entitlement and cites its source. |
| A related passage could reach Gemini even when it lacked the specific answer. | A local model looks for an exact excerpt. Missing evidence and personal-record requests go to support. |
| The original test passed 9 of 15 questions. | The final test passed 15 of 15 with zero Gemini calls. |

## What failed

The original project already supported document uploads, search, and answers from Gemini. The first assignment test exposed three problems. Both versions of the leave policy showed up in one answer, five questions without evidence still reached Gemini, and the system could confuse a general policy with a personal record. A wider test showed the same issue in another domain. Folio found the right motor manual for a warranty question, even though the manual never mentioned a warranty. It also missed some questions that used different words for a fact that was present.

## How I fixed it

- **Use the applicable policy.** I added effective-date and approval checks so the older 18-day policy stays available for historical questions. The current question uses the approved 20-day policy.
- **Check whether the passage answers the question.** I measured scores on six relevant and six irrelevant calibration questions and used the midpoint, ?3.949, as the starting retrieval cutoff. The motor example showed why I needed a separate check for the requested fact.
- **Show the source directly.** I decided to remove answer generation from the final flow. A local model selects an exact excerpt, and Folio displays it with a citation. If the evidence is missing, or the question needs a personal record, the app replies **Please contact support**.

The final assignment run passed all 15 questions. On a separate 72-question set, Folio correctly declined **22 of 22** unavailable questions and correctly quoted **35 of 50** supported answers. It still struggled with some calculations, paraphrases, and multi-passage questions. I kept those failures in the report.

## Where I used AI

I used ChatGPT through Codex to help make code changes and especially to build the larger test set, run it, and compare the answers. Checking dozens of cases manually would have taken much longer. I chose to remove generation from the final version and use exact excerpts as the answer. Gemini was used in earlier evaluation runs. The final application and its retests made zero Gemini calls.
