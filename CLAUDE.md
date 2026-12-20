# Ferncastle Support Bot — project rules

Homework "Ferncastle Support Bot: RAG Meets the Orders Database". Deliverable: a public GitHub repo
(`roni13531/rag-ferncastle`) with Colab notebooks, `prompts/`, `README.md` and `tests.md`.
The assignment says to use Codex; this project uses Claude Code instead (Codex quota exhausted until 25.12,
deadline 22.12). The README states this.

## Prompts
- Save every prompt the user gives in `prompts/` as a numbered `.txt` file (`01_...`, `02_...`).
- Prompt files must never contain a key, password or connection string.

## Supabase
- Project ref `khbsxrgxjdjafwbsnoyr` (shared with other exercises, free plan).
- Orders data is already loaded in schema `ferncastle` (15 customers / 30 products / 42 orders / 64 order items).
- The seed script runs `drop schema ferncastle cascade`, so the vector store lives in a SEPARATE schema,
  `ferncastle_rag`, never in `ferncastle`. Never touch any other schema.
- The Supabase MCP does not work. For any SQL that must run in Supabase, write it to a file in the repo
  and copy it to the clipboard with `pbcopy`; the user runs it in the SQL Editor.
- Decision (prompt 02): the notebooks reach Supabase ONLY through a direct `psycopg` connection
  (`SUPABASE_DB_URI`), for both the vector store and the orders. No REST API / `SupabaseVectorStore`,
  so `ferncastle_rag` is never added to the Data API's exposed schemas. Order reads use a connection
  with `read_only = True` and fixed parameterised SELECTs.

## Secrets
- Colab Secrets names only: `OPENAI_API_KEY`, `OPENAI_MODEL`, `SUPABASE_URL`, `SUPABASE_KEY` (secret key),
  `SUPABASE_DB_URI` (session pooler, port 5432, `?sslmode=require`).
- Never ask the user for a key or password. Never write a key into code, a notebook output, a prompt file
  or git history.

## Bot behaviour
- "Today" is Monday 2027-02-15, defined in exactly one place in the code (`TODAY`).
- Database access is read-only.
- The current customer is set by the application (a conversation parameter), never chosen by the model.

## Repo hygiene
- Notebooks are committed without outputs.
- Before every commit: scan for secrets and show the user the list of files to be committed. Never force push.
- `reference/` (the cloned rag-example repo) is read-only and never committed.

## Ask the user first before
- `rm`, `sudo`, any drop / delete / truncate, anything in Supabase, controlling Chrome or computer use.

## Environment
- Local Python is 3.11.
