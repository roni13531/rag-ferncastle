"""Ferncastle support bot: order tools, calculators, policy retrieval and run log.

Imported by notebooks/2-support-bot.ipynb (which clones this repository) and by tests/.
"""
from .calculators import (CALCULATOR_TOOLS, add_days, cancellation_quote, days_between,
                          price_match_difference, refund_quote)
from .config import EMBEDDING_MODEL, RETRIEVAL_K, TODAY
from .db import Database
from .orders import make_order_tools, not_found_message
from .retrieval import PolicyRetriever, load_pinned_sections, make_search_tool
from .runlog import RUN_LOG, RunLog

__all__ = [
    "TODAY", "EMBEDDING_MODEL", "RETRIEVAL_K", "Database", "RUN_LOG", "RunLog",
    "make_order_tools", "not_found_message", "CALCULATOR_TOOLS", "add_days", "days_between",
    "refund_quote", "price_match_difference", "cancellation_quote",
    "PolicyRetriever", "make_search_tool", "load_pinned_sections",
]
