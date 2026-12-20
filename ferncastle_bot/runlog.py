"""Run log: every tool call records what it asked and what it got back.

This is the evidence that retrieval and database reads are real (assignment, "Done when"):
for each answer we can show the retrieved chunks and the database rows the bot read.
"""
from __future__ import annotations

import json
import threading
from datetime import date, datetime
from decimal import Decimal
from typing import Any


def _jsonable(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


class RunLog:
    """An append-only list of entries for one conversation turn (or one test)."""

    def __init__(self) -> None:
        self.label = ""
        self.entries: list[dict] = []
        self._lock = threading.Lock()

    def reset(self, label: str = "") -> None:
        with self._lock:
            self.label = label
            self.entries = []

    def add(self, kind: str, tool: str, **data: Any) -> None:
        """kind: 'sql', 'retrieval' or 'calc'."""
        with self._lock:
            self.entries.append({"n": len(self.entries) + 1, "kind": kind, "tool": tool, **_jsonable(data)})

    def to_json(self) -> str:
        return json.dumps({"label": self.label, "entries": self.entries}, indent=2, ensure_ascii=False)

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    def summary(self) -> str:
        """A short human-readable view: one block per entry."""
        out = [f"Run log: {self.label}"]
        for e in self.entries:
            if e["kind"] == "retrieval":
                out.append(f"#{e['n']} retrieval  query={e['query']!r}")
                for c in e["chunks"]:
                    out.append(f"     Section {c['section']:<4} score {c['similarity']:.3f}  {c['title']}")
            elif e["kind"] == "sql":
                out.append(f"#{e['n']} sql ({e['tool']})  params={e['params']}  -> {len(e['rows'])} rows")
                for r in e["rows"]:
                    out.append(f"     {r}")
            else:
                out.append(f"#{e['n']} calc {e['tool']}  in={e['inputs']}  out={e['result']}")
        return "\n".join(out)


# The log the tools write to. The application calls RUN_LOG.reset(...) at the start of a turn.
RUN_LOG = RunLog()
