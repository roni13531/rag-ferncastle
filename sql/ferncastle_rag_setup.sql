-- Ferncastle support bot: vector store for the customer policy.
-- Run once in the Supabase SQL Editor. Safe to run again: every statement is
-- "if not exists" or "create or replace".
-- Everything is created inside schema ferncastle_rag. It never touches schema
-- ferncastle (the orders, which the seed script drops and recreates) or any other schema.

-- Resolve the pgvector type and operators wherever pgvector is installed
-- (on Supabase: schema "extensions"). Applies to this SQL Editor session only.
set search_path = ferncastle_rag, extensions, public;

-- 1. A schema of its own, separate from ferncastle.
create schema if not exists ferncastle_rag;

-- 2. pgvector. An extension is installed once per database; if it is already
--    installed (other course examples use it), this does nothing.
create extension if not exists vector with schema extensions;

-- 3. One row per policy chunk: its text, its metadata (section, title, page)
--    and its embedding (text-embedding-3-small = 1536 numbers).
create table if not exists ferncastle_rag.policy_chunks (
  id         bigint generated always as identity primary key,
  content    text  not null,
  metadata   jsonb not null default '{}',
  embedding  vector(1536) not null
);

-- 4. HNSW index for cosine-distance nearest-neighbour search.
create index if not exists policy_chunks_embedding_idx
  on ferncastle_rag.policy_chunks using hnsw (embedding vector_cosine_ops);

-- 5. Whole sections the bot always keeps in its prompt (1.2 definitions,
--    1.3 how we count days). No embedding: read directly, never searched.
create table if not exists ferncastle_rag.policy_sections (
  name     text primary key,   -- 'definitions', 'counting_days'
  section  text not null,      -- '1.2', '1.3'
  title    text not null,
  content  text not null
);

-- 6. Row level security on, no policies: the anon / publishable key reads nothing.
--    The notebooks connect as the database owner (SUPABASE_DB_URI), which bypasses RLS.
alter table ferncastle_rag.policy_chunks   enable row level security;
alter table ferncastle_rag.policy_sections enable row level security;

-- 7. Search function: the match_count chunks closest to a question's embedding.
--    <=> is cosine distance, so 1 - distance is cosine similarity.
create or replace function ferncastle_rag.match_policy_chunks(
  query_embedding vector(1536),
  match_count     int   default 5,
  filter          jsonb default '{}'
)
returns table (id bigint, content text, metadata jsonb, similarity float)
language sql stable
set search_path = ferncastle_rag, extensions, public
as $$
  select
    policy_chunks.id,
    policy_chunks.content,
    policy_chunks.metadata,
    1 - (policy_chunks.embedding <=> query_embedding) as similarity
  from policy_chunks
  where policy_chunks.metadata @> filter
  order by policy_chunks.embedding <=> query_embedding
  limit match_count;
$$;

-- 8. Functions are executable by PUBLIC by default; only the owner needs it here.
revoke all on function ferncastle_rag.match_policy_chunks(vector, int, jsonb) from public;

-- 9. Check: the objects exist (chunks is 0 until notebook 1 runs).
select
  'ferncastle_rag ready' as status,
  (select count(*) from ferncastle_rag.policy_chunks)   as chunks,
  (select count(*) from ferncastle_rag.policy_sections) as sections;
