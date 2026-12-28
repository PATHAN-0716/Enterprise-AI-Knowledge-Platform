# What failed and how it was fixed

The original assistant could find both leave policies, but it gave both 18 and 20 days for a current entitlement question. It also called Gemini for every missing answer. In the live baseline, nine of fifteen cases passed. The most instructive case was a personal travel claim. Its score of 2.347 showed strong similarity to the travel policy even though the policy could never confirm a specific claim.

I separated permission to answer from document similarity. Personal questions stop before retrieval. The index groups revisions by policy and excludes superseded and future versions. Twelve separate calibration questions provided a measurable gap between relevant and unrelated evidence. I fixed the cutoff at the midpoint and checked it again after version filtering. Only qualifying excerpts reach Gemini. The first version accepted exact source lines. The general upgrade permits checked paraphrases and simple equations, then returns support when validation fails.

The first live upgraded run passed all fifteen cases. All five unavailable questions avoided Gemini. One supported answer needed a retry. The earlier connection failures and test setup errors are retained in the run history. This small benchmark cannot establish reliability on a different document collection.

OpenAI Codex assisted with repository inspection, code changes, synthetic policies, evaluation design, terminal runs, tests and documentation. Gemini supplied the live answers. The measured scores came from the local cross-encoder. The test suite uses a stub for predictable generation, while the live evaluator counts real SDK calls. Before submission, review the changes and demonstrate both successful retrieval and deliberate refusal.

On the broader check, a missing June sales figure received a high score against a May report. I added local coverage tests, token-aware sections and a bounded retry. Offline held-out results rose from 29/40 to 31/40. Nine cases still failed, including calculations the quote selector could not perform. The latest live assignment run passed 15/15 with ten SDK calls and none for unavailable questions.
