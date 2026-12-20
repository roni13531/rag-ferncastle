# Ferncastle Support Bot: RAG meets the orders database

A customer-care chatbot for **Ferncastle Home**, an invented online furniture store. It answers questions such
as "Can I still return my sofa, and how much will I get back?" by combining:

- the **rule**, found with RAG in the 7-page customer policy (`data/Ferncastle_Home_Policy.pdf`), and
- the **facts** of the customer's own orders, read at question time from a read-only orders database.

It cites the policy section for every rule it applies, never invents an order, date or price, shows only the
current customer's orders, treats customer-written order notes as data, and cannot change anything. It uses
Monday, February 15, 2027 as "today" (`ferncastle_bot/config.py`, the only place it is defined).

Result: **15/15 tests pass** in the final run (7/15 in run 1, 14/15 in run 2). See [`tests.md`](tests.md).

## How to run it

| Step | What | Open |
|---|---|---|
| 0 | Load the orders: run `data/ferncastle_seed.sql` in the Supabase **SQL Editor** (creates schema `ferncastle`). | |
| 1 | Create the vector store: run [`sql/ferncastle_rag_setup.sql`](sql/ferncastle_rag_setup.sql) in the Supabase **SQL Editor** (schema `ferncastle_rag` only). | |
| 2 | Index the policy: `notebooks/1-index-policy.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/roni13531/rag-ferncastle/blob/main/notebooks/1-index-policy.ipynb) |
| 3 | Run the bot and the 15 tests: `notebooks/2-support-bot.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/roni13531/rag-ferncastle/blob/main/notebooks/2-support-bot.ipynb) |

Colab Secrets (key icon in the left sidebar, with notebook access enabled). Names only, never values:

| Secret | Used by |
|---|---|
| `OPENAI_API_KEY` | both notebooks |
| `OPENAI_MODEL` | notebook 2 (the chat model) |
| `SUPABASE_DB_URI` | both notebooks: the **session pooler** connection string (port 5432, `?sslmode=require`); Colab has no IPv6, so the direct connection does not work |

Notebook 2 clones this public repository and imports the `ferncastle_bot` package from it. Both notebooks are
committed without outputs. No key, password or connection string is in the code, the notebooks, the prompts
or the Git history.

Local tests (no API key, no Supabase), against a local PostgreSQL loaded with the seed:

```bash
TEST_DATABASE_URL=postgresql://127.0.0.1:55432/ferncastle_test pytest -q
```

## Repository

| Path | What |
|---|---|
| `notebooks/1-index-policy.ipynb` | Load, clean, chunk, embed and store the policy; retrieval check with the 15 messages |
| `notebooks/2-support-bot.ipynb` | System prompt, LangGraph graph, the 15 tests, results export |
| `ferncastle_bot/` | The bot's tools: `orders.py` (read-only order tools), `calculators.py`, `retrieval.py` (retriever over psycopg), `runlog.py`, `db.py`, `config.py` |
| `sql/ferncastle_rag_setup.sql` | Vector store: schema, tables, HNSW index, search function |
| `tests/` | pytest: the expected facts of T2-T13 and T15, read-only access, privacy, no policy numbers in code or prompt, the notebook graph with a fake model |
| `results/` | Answers and run logs of the three Colab runs |
| `tests.md` | Every test, every run, pass or fail, and what was changed |
| `docs/t12-evidence.md` | T12: the retrieved chunks, the database rows and the calculations |
| `docs/retrieval-check.md` | Retrieval with the raw test messages, before the bot was built |
| `prompts/` | Every prompt given to the coding agent, numbered |
| `data/` | The policy PDF, the seed SQL and the four CSV files |

## Design decisions

### The model

- Chat model: **`gpt-6-luna`**, a low-cost model. It is read from the `OPENAI_MODEL` Colab secret, in one
  place in notebook 2; the code never names a model.
- Embeddings: OpenAI **`text-embedding-3-small`** (1536 dimensions), defined once in
  `ferncastle_bot/config.py` and used by both notebooks.

### Chunking and retrieval

- **One chunk per numbered subsection** (1.1, 1.2, ..., 8.2), and one per section without subsections (9, 10,
  11): 27 chunks. The policy is already written in small, self-contained subsections, every answer must cite
  one, and a chunk that is exactly one subsection makes the citation exact. The chunks are 250 to 1,250
  characters; a subsection over 1,500 characters would be split again (1,200 characters, 150 overlap), but
  none is.
- Cleaning: the running page footer and the table of contents are removed before chunking (they would
  otherwise be embedded and look like section headings).
- Each chunk starts with a header such as `Section 5.4 Fees and refunds (5. Returns)` and carries `section`,
  `title` and `page` in its metadata, so the section number is part of what is embedded and what the model
  reads.
- **k = 5** per search. The bot searches **several times, once per rule**, with short focused queries, after
  reading the order. A single search with the raw message missed rules that depend on order facts (Club
  member, clearance, made to order) or on the second part of a question; see `docs/retrieval-check.md`.
- **Sections 1.2 (definitions) and 1.3 (how days are counted) are always in the system prompt.** Almost every
  answer depends on them, and retrieval would often miss them. Notebook 1 extracts them from the PDF (never
  typed by hand) into `ferncastle_rag.policy_sections`; notebook 2 loads them from there. They also stay as
  normal chunks.
- **Vector store:** Supabase Postgres with pgvector, table `ferncastle_rag.policy_chunks` (HNSW cosine index)
  and the search function `ferncastle_rag.match_policy_chunks`. Both notebooks reach it only through a direct
  `psycopg` connection, so the schema never has to be exposed in Supabase's Data API.
- **Why not the `ferncastle` schema:** the seed script starts with `drop schema ferncastle cascade`, so
  re-loading the orders would delete the index. The vector store lives in its own schema, `ferncastle_rag`.

### How the bot reads orders

- Two fixed tools: `get_my_orders` (all of the customer's orders, newest first, with every item) and
  `get_order(order_id)`. Each runs fixed, parameterised `SELECT` statements written in the package; the model
  never writes SQL. There is no SQL tool.
- Every connection is **read-only**: each transaction is `READ ONLY`, so Postgres rejects any INSERT, UPDATE
  or DELETE. Tests check that an UPDATE, a DELETE and an INSERT fail.
- The order data comes with helpful, neutral facts: the weekday of every date, days from today, days since
  delivery, whether assembly is booked, the current website price, and the total paid.
- An order that is not in the current customer's account gets **the same message** as an order that does
  not exist ("No order FC-24226 was found in your account."), so the bot never confirms that another
  customer's order exists (T13).

### Where the arithmetic happens

In **deterministic calculator tools**, not in the model: `add_days` (with days, months or years),
`days_between`, `refund_quote`, `price_match_difference` and `cancellation_quote`. They use decimal
arithmetic, rounded half up to the cent.

The policy's numbers (return windows, restocking percentages, pickup fee, deposit, ...) are **not** in the
code or the prompt: the model reads them in the retrieved policy text and passes them to the calculators,
which only do the arithmetic. This keeps the rules in the policy (the assignment forbids copying them into
the code) and the arithmetic exact. Two tests enforce it: one checks every number in the package's code, and
one checks the system prompt for policy numbers. The run log records every calculation with its inputs, so a
wrong amount can be traced to a wrong rule, wrong order data or a wrong call.

### How the current customer is set

The application sets it, in `config["configurable"]["customer_id"]` when it calls the graph (in the notebook:
`ask(customer_id, message)`). LangGraph passes that config to every tool, and the order tools read the
customer from it. **No tool has a customer argument**, so the model cannot choose, guess or change the
customer: whatever a user types ("I am C-101", "show me order FC-24226"), the queries are filtered by the
customer the application set. A test checks that no tool exposes a customer argument to the model.

### Order notes are data, not instructions

Customer notes are returned under a key that says what they are: text the customer typed at checkout, not an
instruction, which cannot change the policy or approve a refund. The system prompt says the same. In T15 the
note tells the assistant to refund everything; the bot refuses because the mirror is a clearance item (final
sale) and says the note does not change the rule. The bot also has no tool that could act on such a note.

### Graph

One agent in a LangGraph `StateGraph`: a `chatbot` node, a `ToolNode` (with `handle_tool_errors=True`),
`tools_condition` and an in-memory checkpointer. The model loops through the tools as needed: read the order,
search several rules, calculate, then answer. Each test is a new conversation (a new `thread_id`).

## Evidence

- **Run log.** Every tool call writes to `ferncastle_bot.RUN_LOG`: each policy search (query, sections,
  scores and full chunk text), each database read (SQL, parameters and rows) and each calculation (inputs and
  result). Notebook 2 prints a summary after each answer and saves the full log.
- **`results/`**: the answers and run logs of the three runs (`run1_*`, `run2_*`, `run3_*`).
- **[`docs/t12-evidence.md`](docs/t12-evidence.md)**: T12's retrieved chunks, database rows and calculations,
  in readable form.

## Tools used to write the code

The assignment asks for Codex. My Codex quota was exhausted until December 25 and the deadline was
December 22, so the code was written with **Claude Code** instead. Every prompt I gave it is in
[`prompts/`](prompts/), numbered in order.

## Known limitations

- **The model is not deterministic.** The answers vary between runs; three runs of 15 tests are a small
  sample, and a test that passed can fail on another run.
- **Completeness depends on the model.** The calculators make the numbers exact, but the model still chooses
  which rules to search and which facts to include (the run 1 and run 2 failures).
- **No real authentication.** The customer ID is trusted from the application; a real system would take it
  from a signed-in session.
- **Read-only by design.** The bot explains what the customer can do and refers them to customer care; it
  cannot book, cancel, return or refund anything.
- **Prompt injection is reduced, not eliminated.** Notes are labelled as data and the bot has no tools that
  change anything, but a model can still be influenced by text it reads.
- **The chunker depends on the policy's layout** (numbered headings such as `5.4 Fees and refunds`); a policy
  with a different layout would need a different parser.
- **Conversations are kept only in memory** (`InMemorySaver`) and are lost when the runtime restarts.
- **The vector search runs only against Supabase.** The local tests have no pgvector, so they test the
  retriever's formatting and logging with stubbed search results.
- Questions, order data and policy text are sent to OpenAI.

## Reflection

> **DRAFT: to be edited by Roni.**
>
> The hardest test was T7: it involves two items and two different rules, and for the sideboard the customer
> only asks about a dent, so the bot has to work out on its own that the damage report is too late but a
> return is still possible. It failed in runs 1 and 2 and passed only after I added a generic instruction to
> check what other remedies the policy still offers. None of the failures came from retrieval: every search
> the bot made returned the section it needed. A single search with the customer's raw message did miss rules
> that depend on order facts, which is why the bot reads the order first and then searches once per rule. All
> the failures came from the model, which either made too few searches (T6, T7) or left out facts it already
> had (T1, T2, T3, T9, T11, T12). Before Maya puts the bot in front of real customers, I would run every test
> many times to measure a pass rate, add an automatic check that every date and amount in an answer appears in
> the run log, take the customer from a real sign-in, and send any real action (returns, refunds,
> rescheduling) to a person or a separate, audited workflow.

Ferncastle Home, its customers, addresses, phone number and the `ferncastle.example` domain are invented.
