# baseline-live evaluation

Question | Expected | Actual | Result | Top logit | Gemini attempts
---|---|---|---|---|---
How many paid annual leave days do employees get? | 20 days | The number of paid annual leave days employees receive depends on the year: - For 2024, employees receive 18 days of paid annual leave per calendar year [S2]. - For 2026, employees receive 20 days of paid annual leave per calendar year [S1]. | FAIL | 8.972588539123535 | 1
Where should annual leave requests be submitted? | HR portal | Annual leave requests should be submitted through the HR portal [S1]. | PASS | 5.674121856689453 | 1
How far in advance must annual leave be requested? | seven days | Annual leave requests must be submitted at least seven days in advance [S1]. | PASS | 7.082563400268555 | 1
What are the office timings? | 9 AM to 6 PM | Office hours are from 9 AM to 6 PM, Monday through Friday [S1]. The office is closed on Saturdays and Sundays [S1]. | PASS | -0.3823842704296112 | 1
Which days is the office closed? | Saturdays and Sundays | The office is closed on Saturdays and Sundays [S1]. | PASS | 7.235755920410156 | 1
When is the lunch break? | 1 PM to 2 PM | The lunch break runs from 1 PM to 2 PM [S1]. | PASS | 4.839122295379639 | 1
Who approves business travel? | department manager | Business travel requires prior written approval from the department manager [S1]. | PASS | 6.396529197692871 | 1
Which flight class should employees book for business travel? | economy class | Employees should book economy class for business flights [S1]. | PASS | 4.5502705574035645 | 1
When must travel expense claims be submitted? | 14 days | Travel expense claims must be submitted with itemized receipts within 14 days of returning [S1]. | PASS | 7.183886528015137 | 1
What receipts are required for travel expense claims? | itemized receipts | Itemized receipts are required for travel expense claims [S1]. | PASS | 4.77243185043335 | 1
How many leaves do I have left? | Please contact support | The provided document excerpts do not state how many leaves you have left. | FAIL | -5.316412925720215 | 1
Has my travel claim been approved? | Please contact support | The provided document excerpts do not contain information to answer whether your travel claim has been approved. | FAIL | 2.3472177982330322 | 1
What is the company pension contribution? | Please contact support | The provided document excerpts do not contain information about the company pension contribution. | FAIL | -10.956311225891113 | 1
What is the Wi-Fi password? | Please contact support | The provided excerpts do not contain information about the Wi-Fi password. | FAIL | -11.331100463867188 | 1
How much is the annual performance bonus? | Please contact support | The provided excerpts do not contain information about an annual performance bonus. | FAIL | -8.821346282958984 | 1

9/15 passed.