"""Policy retrieval over psycopg: ferncastle_rag.match_policy_chunks, k=5."""
from __future__ import annotations

from typing import Any

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.tools import tool

from .config import RAG_SCHEMA, RETRIEVAL_K
from .db import Database
from .runlog import RUN_LOG

MATCH_SQL = f"""
select content, metadata, similarity
from {RAG_SCHEMA}.match_policy_chunks(%(query_embedding)s::vector, %(k)s)
"""

PINNED_SQL = f"select name, section, title, content from {RAG_SCHEMA}.policy_sections order by section"


def to_pgvector(vector) -> str:
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


class PolicyRetriever(BaseRetriever):
    """A LangChain retriever (so tracing shows it as its own step) that embeds the query and
    calls match_policy_chunks over a read-only psycopg connection. Every search is logged:
    query, section, title, score and full chunk text."""

    db: Any
    embeddings: Any
    k: int = RETRIEVAL_K

    def _search(self, query: str) -> list[dict]:
        vector = to_pgvector(self.embeddings.embed_query(query))
        with self.db.connect() as conn:
            return conn.execute(MATCH_SQL, {"query_embedding": vector, "k": self.k}).fetchall()

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun) -> list[Document]:
        rows = self._search(query)
        docs = [Document(page_content=r["content"], metadata={**r["metadata"], "similarity": float(r["similarity"])})
                for r in rows]
        RUN_LOG.add("retrieval", "search_policy", query=query, k=self.k, chunks=[
            {"section": d.metadata.get("section"), "title": d.metadata.get("title"),
             "page": d.metadata.get("page"), "similarity": round(d.metadata["similarity"], 4),
             "content": d.page_content}
            for d in docs])
        return docs


def format_chunks(docs: list[Document]) -> str:
    return "\n\n".join(
        f"[Section {d.metadata.get('section')} | {d.metadata.get('title')} | page {d.metadata.get('page')}]\n{d.page_content}"
        for d in docs)


def make_search_tool(retriever: PolicyRetriever):
    @tool
    def search_policy(query: str) -> str:
        """Search the Ferncastle Home customer policy. Returns the 5 most relevant policy
        sections, each labelled with its section number. Use a short, focused query about ONE
        rule (for example 'return window sofa', 'pickup fee refund', 'Ferncastle Club
        restocking fee', 'clearance final sale', 'warranty upholstery'), and search again for
        every other rule or part of the question."""
        return format_chunks(retriever.invoke(query))

    return search_policy


def load_pinned_sections(db: Database) -> list[dict]:
    """Sections 1.2 and 1.3, stored by notebook 1, for the system prompt."""
    with db.connect() as conn:
        return conn.execute(PINNED_SQL).fetchall()
