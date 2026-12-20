"""Notebook 2 without an API key: its graph-building cells run with a scripted fake chat model,
the real order tools (local database), a stubbed policy search and stubbed Sections 1.2/1.3.

Only the cells marked "# [local-test]" are executed; the Colab-only cells (install, clone,
secrets, OpenAI clients, downloads) are not.
"""
import json
from pathlib import Path

import pytest

pytest.importorskip("langgraph")

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402

from ferncastle_bot import PolicyRetriever  # noqa: E402

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks" / "2-support-bot.ipynb"


class ScriptedToolModel(GenericFakeChatModel):
    """Returns the scripted messages in order; bind_tools records the tool names."""
    bound_tools: list = []

    def bind_tools(self, tools, **kwargs):
        self.bound_tools = [t.name for t in tools]
        return self


class FakeEmbeddings:
    def embed_query(self, text):
        return [0.0] * 1536


PINNED = [
    {"name": "definitions", "section": "1.2", "title": "Definitions", "content": "(definitions text)"},
    {"name": "counting_days", "section": "1.3", "title": "How we count days", "content": "(counting text)"},
]


def notebook_cells():
    nb = json.loads(NOTEBOOK.read_text())
    return nb, ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def test_notebook_is_valid_and_has_no_outputs():
    nb, _ = notebook_cells()
    assert nb["nbformat"] == 4
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["outputs"] == [] and c["execution_count"] is None


def test_notebook_has_no_secret_values():
    text = NOTEBOOK.read_text()
    for marker in ("sk-", "sb_secret_", "postgresql://", "eyJ"):
        assert marker not in text


@pytest.fixture
def notebook_namespace(db, monkeypatch):
    rows = [{"content": "Section 5.1 Return windows (5. Returns)\n...", "similarity": 0.6,
             "metadata": {"section": "5.1", "title": "Return windows", "page": 4}}]
    monkeypatch.setattr(PolicyRetriever, "_search", lambda self, q: rows)
    script = iter([
        AIMessage(content="", tool_calls=[{"name": "get_my_orders", "args": {}, "id": "c1"}]),
        AIMessage(content="", tool_calls=[
            {"name": "search_policy", "args": {"query": "return window bed"}, "id": "c2"},
            {"name": "add_days", "args": {"start_date": "2027-02-03", "days": 30}, "id": "c3"},
        ]),
        AIMessage(content="Your order FC-24261 is dispatched; delivery Thursday, February 18, 2027 (Section 3.2)."),
    ])
    ns = {
        "db": db,
        "retriever": PolicyRetriever(db=db, embeddings=FakeEmbeddings()),
        "pinned_sections": PINNED,
        "chat_model": ScriptedToolModel(messages=script),
    }
    _, cells = notebook_cells()
    for src in cells:
        if src.startswith("# [local-test]"):
            exec(src, ns)
    return ns


def test_system_prompt(notebook_namespace):
    prompt = notebook_namespace["SYSTEM_PROMPT"]
    assert prompt.startswith("Today is Monday, February 15, 2027 (2027-02-15).")
    assert "Section 1.2 Definitions\n(definitions text)" in prompt
    assert "Section 1.3 How we count days" in prompt
    # How to work, not the rules: none of the policy's numbers are written in it.
    for number in ("30 days", "15%", "$79", "14 days", "100-night", "25%", "$40", "$149"):
        assert number not in prompt


def test_graph_runs_tools_with_customer_from_config(notebook_namespace):
    ns = notebook_namespace
    assert ns["chat_model"].bound_tools == [
        "get_my_orders", "get_order", "search_policy",
        "add_days", "days_between", "refund_quote", "price_match_difference", "cancellation_quote"]
    answer, log = ns["ask"]("C-104", "When is my bed being delivered?", label="T2")
    assert "FC-24261" in answer
    kinds = [(e["kind"], e["tool"]) for e in log["entries"]]
    assert ("sql", "get_my_orders") in kinds
    assert ("retrieval", "search_policy") in kinds
    assert ("calc", "add_days") in kinds
    sql_params = [e["params"] for e in log["entries"] if e["kind"] == "sql"]
    assert all(p["customer_id"] == "C-104" for p in sql_params)
    summary = ns["summarize"](log)
    assert "Orders read: FC-24071, FC-24261" in summary
    assert "search 'return window bed' -> sections 5.1" in summary
    assert summary.startswith("Tools called: get_my_orders, search_policy, add_days")


def test_each_ask_is_a_new_conversation(notebook_namespace):
    ns = notebook_namespace
    ns["chat_model"].messages = iter([AIMessage(content="one"), AIMessage(content="two")])
    a1, _ = ns["ask"]("C-104", "hi", label="A")
    a2, log2 = ns["ask"]("C-104", "hi", label="B")
    assert (a1, a2) == ("one", "two")
    assert log2["label"] == "B" and log2["entries"] == []


def test_graph_shape(notebook_namespace):
    mermaid = notebook_namespace["graph"].get_graph().draw_mermaid()
    for part in ("chatbot", "tools", "__start__", "__end__"):
        assert part in mermaid
