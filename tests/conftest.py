"""Test setup: a local PostgreSQL database loaded with data/ferncastle_seed.sql.

No API keys and no Supabase. Set TEST_DATABASE_URL to point elsewhere; the default is the
local database ferncastle_test on 127.0.0.1:55432 (user = your OS user).
"""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ferncastle_bot import RUN_LOG, Database, make_order_tools  # noqa: E402

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://127.0.0.1:55432/ferncastle_test")


@pytest.fixture(scope="session")
def db():
    return Database(TEST_DATABASE_URL)


@pytest.fixture(scope="session")
def order_tools(db):
    return {t.name: t for t in make_order_tools(db)}


@pytest.fixture(autouse=True)
def fresh_log():
    RUN_LOG.reset("test")
    yield


def as_customer(customer_id):
    """What the application passes: the customer is in the config, not in the tool arguments."""
    return {"configurable": {"customer_id": customer_id}}


@pytest.fixture
def my_orders(order_tools):
    def call(customer_id):
        return json.loads(order_tools["get_my_orders"].invoke({}, config=as_customer(customer_id)))
    return call


@pytest.fixture
def one_order(order_tools):
    def call(customer_id, order_id):
        out = order_tools["get_order"].invoke({"order_id": order_id}, config=as_customer(customer_id))
        try:
            return json.loads(out)
        except json.JSONDecodeError:
            return out
    return call
