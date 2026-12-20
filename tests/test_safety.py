"""Read-only access, customer from the config only, run log, retriever logging, no policy numbers."""
import ast
import json
from pathlib import Path

import psycopg
import pytest
from langchain_core.documents import Document

from ferncastle_bot import RUN_LOG, PolicyRetriever, make_search_tool
from ferncastle_bot.config import TODAY

PACKAGE = Path(__file__).resolve().parents[1] / "ferncastle_bot"


def test_connection_is_read_only(db):
    with db.connect() as conn:
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            conn.execute("update ferncastle.orders set status = 'cancelled' where order_id = 'FC-24261'")


def test_delete_and_insert_also_fail(db):
    with db.connect() as conn:
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            conn.execute("delete from ferncastle.order_items")
        conn.rollback()
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            conn.execute("insert into ferncastle.customers (customer_id, full_name, email, city, delivery_zone, club_member) "
                         "values ('C-999', 'x', 'x', 'x', 'A', false)")


def test_data_unchanged(db):
    with db.connect() as conn:
        assert conn.execute("select status from ferncastle.orders where order_id = 'FC-24261'").fetchone()["status"] == "dispatched"
        assert conn.execute("select count(*) as n from ferncastle.order_items").fetchone()["n"] == 64


def test_tools_take_no_customer_argument(order_tools):
    for t in order_tools.values():
        visible = set(t.tool_call_schema.model_json_schema().get("properties", {}))
        assert not any("customer" in name for name in visible), (t.name, visible)


def test_missing_customer_is_an_error(order_tools):
    with pytest.raises(ValueError):
        order_tools["get_my_orders"].invoke({}, config={"configurable": {}})


def test_order_id_text_cannot_widen_the_query(one_order):
    # The order id is a bound parameter: SQL in it is just a string that matches nothing.
    out = one_order("C-104", "FC-24226' or '1'='1")
    assert isinstance(out, str) and out.startswith("No order")


def test_run_log_records_sql_and_rows(my_orders):
    my_orders("C-111")
    sql_entries = [e for e in RUN_LOG.entries if e["kind"] == "sql"]
    assert len(sql_entries) == 2
    assert sql_entries[1]["params"]["customer_id"] == "C-111"
    order_ids = {r["order_id"] for r in sql_entries[1]["rows"]}
    assert "FC-24236" in order_ids and all(r for r in sql_entries[1]["rows"])
    json.loads(RUN_LOG.to_json())


def test_calculator_tools_are_logged():
    from ferncastle_bot.calculators import refund_quote_tool
    refund_quote_tool.invoke({"lines": [{"label": "x", "unit_price_paid": 100, "restocking_percent": 10}], "pickup_fee": 5})
    e = RUN_LOG.entries[-1]
    assert e["kind"] == "calc" and e["tool"] == "refund_quote" and e["result"]["total_refund"] == 85


class FakeEmbeddings:
    def embed_query(self, text):
        return [0.0] * 1536


def test_retriever_logs_query_sections_scores_and_text(monkeypatch):
    rows = [
        {"content": "Section 5.4 Fees and refunds (5. Returns)\n...pickup fee...", "metadata": {"section": "5.4", "title": "Fees and refunds", "page": 4}, "similarity": 0.61},
        {"content": "Section 5.2 Final sale items (5. Returns)\n...", "metadata": {"section": "5.2", "title": "Final sale items", "page": 4}, "similarity": 0.55},
    ]
    retriever = PolicyRetriever(db=None, embeddings=FakeEmbeddings())
    monkeypatch.setattr(PolicyRetriever, "_search", lambda self, q: rows)
    text = make_search_tool(retriever).invoke({"query": "pickup fee"})
    assert "[Section 5.4 | Fees and refunds | page 4]" in text
    e = RUN_LOG.entries[-1]
    assert e["kind"] == "retrieval" and e["query"] == "pickup fee" and e["k"] == 5
    assert [c["section"] for c in e["chunks"]] == ["5.4", "5.2"]
    assert e["chunks"][0]["similarity"] == 0.61 and "pickup fee" in e["chunks"][0]["content"]


def test_today_is_fixed():
    assert TODAY.isoformat() == "2027-02-15" and TODAY.strftime("%A") == "Monday"


def test_no_policy_numbers_in_the_package():
    """The rules live in the policy, not in the code. Every numeric literal in the package's
    code is checked (strings and comments are not code). Allowed: 0 and 1, the settings TODAY
    and RETRIEVAL_K in config.py, MONTHS_PER_YEAR (the calendar), the 100 in 'percent / 100', digits passed to round(), and
    JSON indent. Anything else, such as 15, 30 or 79, fails."""
    offenders = []
    for path in PACKAGE.glob("*.py"):
        tree = ast.parse(path.read_text())
        allowed_nodes = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") in ("TODAY", "RETRIEVAL_K", "MONTHS_PER_YEAR") for t in node.targets):
                allowed_nodes |= {id(n) for n in ast.walk(node)}
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "round" and len(node.args) == 2:
                allowed_nodes.add(id(node.args[1]))
            if isinstance(node, ast.keyword) and node.arg == "indent":
                allowed_nodes.add(id(node.value))
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and \
                    isinstance(node.right, ast.Constant) and node.right.value == 100:
                allowed_nodes.add(id(node.right))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float) \
                    and node.value not in (0, 1) and id(node) not in allowed_nodes:
                offenders.append(f"{path.name}:{node.lineno}: {node.value}")
    assert offenders == []
