"""Read-only database access."""
from __future__ import annotations

import psycopg
from psycopg.rows import dict_row

from .config import ORDERS_SCHEMA, RAG_SCHEMA


class Database:
    """Opens read-only connections to the orders database (and the vector store).

    Two layers keep the bot read-only:
    1. every transaction is READ ONLY (psycopg `read_only`, plus the session default),
       so Postgres itself rejects INSERT / UPDATE / DELETE / DDL;
    2. the tools only run fixed, parameterised SELECT statements defined in this package.
       The model never writes SQL.
    """

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def connect(self) -> psycopg.Connection:
        conn = psycopg.connect(self._dsn, row_factory=dict_row, autocommit=False)
        conn.read_only = True
        conn.execute("set session characteristics as transaction read only")
        conn.execute(f"set search_path = {RAG_SCHEMA}, {ORDERS_SCHEMA}, extensions, public")
        conn.commit()
        return conn
