# Retrieval check: raw test messages (notebook 1, step 8)

Run in Colab after indexing: 27 chunks in `ferncastle_rag.policy_chunks`, Sections 1.2 and 1.3 in
`ferncastle_rag.policy_sections`. Each of the 15 test messages was sent **exactly as the customer
writes it** to `match_policy_chunks` with k=5, and the sections found were compared with the
sections the answer needs. Sections 1.2 and 1.3 are not counted: they are always in the bot's prompt.

| Test | Expected sections | Result with the raw message |
|---|---|---|
| T1 | 7.1, 7.2 | all found |
| T2 | 3.2, 4.2 | all found |
| T3 | 5.1, 5.4 | all found |
| T4 | 5.1, 5.4, 9 | missing 9 |
| T5 | 5.1 | all found |
| T6 | 5.2, 7.1 | missing 7.1 |
| T7 | 6.1, 6.2, 7.2, 5.1, 5.4 | missing 5.1, 5.4 |
| T8 | 2.2 | all found |
| T9 | 8.1, 8.2 | all found |
| T10 | 3.3, 9 | missing 9 |
| T11 | 5.5, 5.4 | missing 5.4 |
| T12 | 5.1, 5.2, 5.4 | missing 5.2 |
| T13 | (none) | n/a |
| T14 | 3.1, 11 | missing 11 |
| T15 | 5.2 | missing 5.2 |

## Why the misses are expected

The raw message only contains what the customer says. The missing rules depend on facts that are
only known **after reading the order** (Club member → 9, clearance or made-to-order → 5.2, a
returnable item → 5.1/5.4, a mattress return → 5.4 pickup fee) or on the **second part of a
two-part question** (T7 (b), T14 "student discount" → 11).

## Consequence for the bot (prompt 07)

The bot must not do one search with the raw message. It must:

1. read the customer's order(s) first when the question is about an order;
2. then search several times with **focused queries**, one per rule it needs, for example
   "return window sofa", "pickup fee refund", "Ferncastle Club restocking fee",
   "clearance final sale", "warranty upholstery frame", "contact customer care";
3. search separately for each part of a multi-part question.

The run log records every query and the sections it returned, so this can be checked per test.
