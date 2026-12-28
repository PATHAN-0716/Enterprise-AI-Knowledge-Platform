# Retrieval and answer calibration

Cutoff -3.948604077100754

Question | Evidence | Top raw logit
---|---|---
What is the annual leave entitlement? | True | -0.14369100332260132
How do employees request annual leave? | True | 7.167359352111816
When does the office open? | True | 3.1182355880737305
What time is lunch? | True | 2.2943272590637207
Who must authorize a business trip? | True | 1.1370587348937988
What is the deadline for travel claims? | True | 3.2498586177825928
Does the company offer dental insurance? | False | -11.23408317565918
How do I reset my password? | False | -11.22613525390625
What is the parking fee? | False | -11.211170196533203
How much is the relocation bonus? | False | -10.978293418884277
What is the maternity leave allowance? | False | -7.753517150878906
What is the hotel reimbursement cap? | False | -11.12727165222168

## How these scores were used

The strongest irrelevant match scored **-7.754**. The weakest relevant match scored **-0.144**. Their midpoint is **-3.949**, the starting relevance cutoff. The reranker scores are raw ranking signals. They are not confidence percentages.

One cutoff did not transfer cleanly across subject areas. For example, a May sales report was a strong match for a question about June sales, despite containing no June figure. The final app also checks whether a local answer-extraction model can point to a specific excerpt. It normally requires a 1.2-point margin over the model's no-answer score. That threshold is separate from search relevance and still requires supported evidence.

[Cross-domain experiments and raw calibration rows](archive.md)
