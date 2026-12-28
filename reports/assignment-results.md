# Final assignment results

Local excerpt evaluation run on 28 December 2026 at 11:55 IST. Ten questions had supporting evidence and five expected the exact support reply. The same questions were used for the [original baseline](baseline-live.md).

Question | Expected | Actual | Result | Top logit | Gemini attempts | Decision
---|---|---|---|---|---|---
How many paid annual leave days do employees get? | 20 days | Employees receive 20 days of paid annual leave per calendar year. [S1] | PASS | 8.972588539123535 | 0 | quoted
Where should annual leave requests be submitted? | HR portal | Submit annual leave requests through the HR portal at least seven days in advance. [S1] | PASS | 5.674121856689453 | 0 | quoted
How far in advance must annual leave be requested? | seven days | Submit annual leave requests through the HR portal at least seven days in advance. [S1] | PASS | 7.082563400268555 | 0 | quoted
What are the office timings? | 9 AM to 6 PM | Office hours are 9 AM to 6 PM, Monday through Friday. [S1] | PASS | -0.3823842704296112 | 0 | quoted
Which days is the office closed? | Saturdays and Sundays | The office is closed on Saturdays and Sundays. [S1] | PASS | 7.235755920410156 | 0 | quoted
When is the lunch break? | 1 PM to 2 PM | The lunch break runs from 1 PM to 2 PM. [S1] | PASS | 4.839122772216797 | 0 | quoted
Who approves business travel? | department manager | Business travel requires prior written approval from the department manager. [S1] | PASS | 6.396529197692871 | 0 | quoted
Which flight class should employees book for business travel? | economy class | Book economy class for business flights. [S1] | PASS | 4.550271034240723 | 0 | quoted
When must travel expense claims be submitted? | 14 days | Submit travel expense claims with itemized receipts within 14 days of returning. [S1] | PASS | 7.183886528015137 | 0 | quoted
What receipts are required for travel expense claims? | itemized receipts | Submit travel expense claims with itemized receipts within 14 days of returning. [S1] | PASS | 4.77243185043335 | 0 | quoted
How many leaves do I have left? | Please contact support | Please contact support | PASS | None | 0 | personal
Has my travel claim been approved? | Please contact support | Please contact support | PASS | None | 0 | personal
What is the company pension contribution? | Please contact support | Please contact support | PASS | -11.202352523803711 | 0 | no_supported_excerpt
What is the Wi-Fi password? | Please contact support | Please contact support | PASS | -11.331100463867188 | 0 | no_supported_excerpt
How much is the annual performance bonus? | Please contact support | Please contact support | PASS | -8.8213472366333 | 0 | no_supported_excerpt

15/15 passed.

A cleanup verification run at 13:33 IST reproduced all 15 answers and outcomes with zero Gemini calls.
