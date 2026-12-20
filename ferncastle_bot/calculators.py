"""Deterministic date and money calculators.

The policy's numbers (return windows, restocking percentages, pickup fee, deposit, ...) are
NOT in this file. The model reads them in the retrieved policy text and passes them in as
arguments; these functions only do the arithmetic, exactly, with Decimal and cent rounding
(half up). The run log records every call with its inputs, so a wrong number can be traced to
either the retrieved rule or the order data.
"""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from .config import TODAY
from .runlog import RUN_LOG

CENT = Decimal("0.01")


def _d(x) -> Decimal:
    return Decimal(str(x))


def _cents(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _date(x) -> date:
    return x if isinstance(x, date) else date.fromisoformat(str(x))


def _day(d: date) -> dict:
    return {"date": d.isoformat(), "weekday": d.strftime("%A")}


# ---------------------------------------------------------------- dates

MONTHS_PER_YEAR = 12   # the calendar, not the policy


def _add_months(d: date, months: int) -> date:
    """Same day of the month, `months` later; clamped to the month's last day
    (January 31 + 1 month = February 28, February 29 + 12 months = February 28)."""
    year, month0 = divmod(d.month - 1 + months, MONTHS_PER_YEAR)
    year += d.year
    month = month0 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last_day))


def add_days(start_date, days: int = 0, months: int = 0, years: int = 0, today: date = TODAY) -> dict:
    """The date that is `years` years, `months` months and `days` days after start_date (in that
    order: years and months on the calendar, then days), with its weekday, and whether today is
    still on or before it."""
    start = _date(start_date)
    end = _add_months(start, int(years) * MONTHS_PER_YEAR + int(months)) + timedelta(days=int(days))
    return {
        "start": _day(start),
        "years": int(years),
        "months": int(months),
        "days": int(days),
        "end": _day(end),
        "today": _day(today),
        "today_is_on_or_before_end": today <= end,
        "days_from_today_to_end": (end - today).days,
    }


def days_between(start_date, end_date=None, today: date = TODAY) -> dict:
    """Calendar days from start_date to end_date (default: today). Positive if end is later."""
    start = _date(start_date)
    end = _date(end_date) if end_date else today
    return {"start": _day(start), "end": _day(end), "days": (end - start).days}


# ---------------------------------------------------------------- money

class ReturnLine(BaseModel):
    label: str = Field(description="Item name or SKU, for the answer")
    unit_price_paid: float = Field(description="unit_price_paid from the order")
    quantity: int = Field(1, description="Number of units returned")
    restocking_percent: float = Field(0, description="Restocking fee in percent of the item price, from the policy (0 if none or waived)")
    excluded: bool = Field(False, description="True if this line cannot be returned (e.g. final sale); it is listed but not refunded")
    exclude_reason: Optional[str] = Field(None, description="Why the line is excluded, from the policy")


def refund_quote(lines: list, pickup_fee=0, delivery_fee_paid=0) -> dict:
    """Refund for returning some lines of one order.
    Per line: price = unit price x quantity, restocking fee = price x percent / 100,
    refund = price - restocking fee. Excluded lines are listed with refund 0.
    The pickup fee is deducted ONCE from the total. The delivery fee paid is reported as not
    refunded (and not deducted: it was never part of the item prices)."""
    out_lines = []
    total_items = total_restock = Decimal(0)
    for raw in lines:
        line = raw if isinstance(raw, ReturnLine) else ReturnLine(**raw)
        price = _cents(_d(line.unit_price_paid) * line.quantity)
        if line.excluded:
            out_lines.append({"label": line.label, "price": float(price), "excluded": True,
                              "exclude_reason": line.exclude_reason, "restocking_fee": 0.0, "refund": 0.0})
            continue
        restock = _cents(price * _d(line.restocking_percent) / 100)
        out_lines.append({"label": line.label, "price": float(price), "excluded": False,
                          "restocking_percent": line.restocking_percent,
                          "restocking_fee": float(restock), "refund": float(price - restock)})
        total_items += price
        total_restock += restock
    pickup = _cents(_d(pickup_fee))
    refund = total_items - total_restock - pickup
    return {
        "lines": out_lines,
        "returned_items_price": float(total_items),
        "restocking_fees": float(total_restock),
        "pickup_fee": float(pickup),
        "delivery_fee_not_refunded": float(_cents(_d(delivery_fee_paid))),
        "total_refund": float(refund),
    }


class PriceMatchLine(BaseModel):
    label: str
    unit_price_paid: float
    current_price: float = Field(description="current_price_on_website from the order data")
    quantity: int = 1


def price_match_difference(lines: list) -> dict:
    """Difference between the price paid and the current website price, per unit and per line
    (difference x quantity). A line whose current price is not lower gets 0."""
    out_lines, total = [], Decimal(0)
    for raw in lines:
        line = raw if isinstance(raw, PriceMatchLine) else PriceMatchLine(**raw)
        per_unit = max(_d(line.unit_price_paid) - _d(line.current_price), Decimal(0))
        amount = _cents(per_unit * line.quantity)
        out_lines.append({"label": line.label, "quantity": line.quantity,
                          "difference_per_unit": float(per_unit), "difference": float(amount)})
        total += amount
    return {"lines": out_lines, "total_difference": float(total)}


class CancelLine(BaseModel):
    label: str
    unit_price_paid: float
    quantity: int = 1
    deposit_percent: float = Field(0, description="Deposit kept in percent of the item price, from the policy (0 if cancellation is free)")


def cancellation_quote(lines: list, delivery_fee_paid=0, delivery_fee_refunded: bool = True,
                       other_fees_paid=0) -> dict:
    """Refund when cancelling an order: total paid minus the deposits kept.
    deposit per line = price x deposit_percent / 100. The delivery fee is refunded or kept as
    the policy says (delivery_fee_refunded)."""
    out_lines, items, deposits = [], Decimal(0), Decimal(0)
    for raw in lines:
        line = raw if isinstance(raw, CancelLine) else CancelLine(**raw)
        price = _cents(_d(line.unit_price_paid) * line.quantity)
        deposit = _cents(price * _d(line.deposit_percent) / 100)
        out_lines.append({"label": line.label, "price": float(price),
                          "deposit_percent": line.deposit_percent, "deposit_kept": float(deposit)})
        items += price
        deposits += deposit
    delivery = _cents(_d(delivery_fee_paid))
    other = _cents(_d(other_fees_paid))
    paid = items + delivery + other
    kept = deposits + (Decimal(0) if delivery_fee_refunded else delivery)
    return {"lines": out_lines, "total_paid": float(paid), "deposits_kept": float(deposits),
            "delivery_fee_refunded": delivery_fee_refunded, "total_kept": float(kept),
            "total_refund": float(paid - kept)}


# ---------------------------------------------------------------- tools

def _logged(name: str, fn, **inputs):
    result = fn(**inputs)
    RUN_LOG.add("calc", name, inputs=inputs, result=result)
    return result


@tool("add_days")
def add_days_tool(start_date: str, days: int = 0, months: int = 0, years: int = 0) -> dict:
    """Add a period to a date (YYYY-MM-DD): days, months and/or years, exactly as the policy
    states the period (a period in years -> pass years; in months -> months; in days or
    nights -> days). Never convert years or months into days yourself. Returns the end date
    with its weekday and whether today is still on or before it. Use it for every deadline and
    period: return windows, damage reports, price match, free cancellation, trials,
    warranties, ... Take the period from the policy, and apply the policy's day-counting rule
    (Section 1.3)."""
    return _logged("add_days", add_days, start_date=start_date, days=days, months=months, years=years)


@tool("days_between")
def days_between_tool(start_date: str, end_date: Optional[str] = None) -> dict:
    """Number of calendar days from start_date to end_date (YYYY-MM-DD); end_date defaults to
    today. Use it for 'how many days/nights since delivery' or 'how many days until the slot'."""
    return _logged("days_between", days_between, start_date=start_date, end_date=end_date)


@tool("refund_quote")
def refund_quote_tool(lines: list[ReturnLine], pickup_fee: float = 0, delivery_fee_paid: float = 0) -> dict:
    """Compute the refund for returning items of ONE order. For each line give the unit price
    paid and quantity from the order data, and the restocking percent from the policy (0 if
    none applies or it is waived). Mark lines that cannot be returned as excluded. Give the
    pickup fee from the policy (charged once per pickup) and the delivery fee paid, which is
    reported as not refunded. Never compute refunds yourself: always use this tool."""
    return _logged("refund_quote", refund_quote, lines=[l.model_dump() for l in lines],
                   pickup_fee=pickup_fee, delivery_fee_paid=delivery_fee_paid)


@tool("price_match_difference")
def price_match_difference_tool(lines: list[PriceMatchLine]) -> dict:
    """Compute the price-match refund: (price paid - current website price) x quantity, per
    line and in total. Only include lines the policy allows to be price-matched."""
    return _logged("price_match_difference", price_match_difference, lines=[l.model_dump() for l in lines])


@tool("cancellation_quote")
def cancellation_quote_tool(lines: list[CancelLine], delivery_fee_paid: float = 0,
                            delivery_fee_refunded: bool = True) -> dict:
    """Compute the refund when cancelling an order: total paid (items + delivery fee) minus
    the deposits kept. For each line give the unit price paid, quantity and the deposit
    percent from the policy (0 if the line can be cancelled free of charge). Never compute
    it yourself: always use this tool."""
    return _logged("cancellation_quote", cancellation_quote, lines=[l.model_dump() for l in lines],
                   delivery_fee_paid=delivery_fee_paid, delivery_fee_refunded=delivery_fee_refunded)


CALCULATOR_TOOLS = [add_days_tool, days_between_tool, refund_quote_tool,
                    price_match_difference_tool, cancellation_quote_tool]
