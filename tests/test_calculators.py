"""add_days with years and months: calendar arithmetic, so the model never converts years to days."""
from ferncastle_bot import add_days
from ferncastle_bot.calculators import add_days_tool


def test_years():
    r = add_days("2027-02-10", years=10)                     # crosses the leap days of 2028, 2032, 2036
    assert r["end"] == {"date": "2037-02-10", "weekday": "Tuesday"}
    assert r["years"] == 10 and r["days"] == 0 and r["today_is_on_or_before_end"] is True


def test_one_year_over_a_leap_day():
    assert add_days("2027-03-01", years=1)["end"]["date"] == "2028-03-01"
    assert add_days("2028-02-29", years=1)["end"]["date"] == "2029-02-28"    # clamped


def test_months():
    assert add_days("2027-01-31", months=1)["end"]["date"] == "2027-02-28"   # clamped to month end
    assert add_days("2027-11-15", months=3)["end"]["date"] == "2028-02-15"   # crosses a year
    assert add_days("2027-02-15", months=6)["end"] == {"date": "2027-08-15", "weekday": "Sunday"}


def test_days_unchanged():
    r = add_days("2027-02-03", 30)
    assert r["end"] == {"date": "2027-03-05", "weekday": "Friday"} and r["days"] == 30


def test_combined_years_months_days():
    assert add_days("2027-01-31", years=1, months=1, days=1)["end"]["date"] == "2028-03-01"


def test_past_period():
    r = add_days("2025-01-10", years=2)
    assert r["end"]["date"] == "2027-01-10" and r["today_is_on_or_before_end"] is False


def test_tool_accepts_years_and_logs_it():
    from ferncastle_bot import RUN_LOG
    out = add_days_tool.invoke({"start_date": "2027-02-10", "years": 10})
    assert out["end"]["date"] == "2037-02-10"
    assert RUN_LOG.entries[-1]["inputs"] == {"start_date": "2027-02-10", "days": 0, "months": 0, "years": 10}
