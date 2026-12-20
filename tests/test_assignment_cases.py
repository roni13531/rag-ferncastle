"""T2-T13 and T15: the order tools + calculators reproduce the assignment's expected facts.

The policy numbers (30 days, 15%, $79, ...) appear only HERE, standing in for what the model
reads in the retrieved policy text. The package itself contains none of them.
"""
from ferncastle_bot import (add_days, cancellation_quote, days_between, not_found_message,
                            price_match_difference, refund_quote)


def item(order, sku):
    return next(i for i in order["items"] if i["sku"] == sku)


def order_by_id(data, order_id):
    return next(o for o in data["orders"] if o["order_id"] == order_id)


# Policy numbers as the model would read them in the retrieved sections.
RETURN_WINDOW_DAYS = 30          # 5.1
RESTOCKING_PERCENT = 15          # 5.1 (furniture)
PICKUP_FEE = 79                  # 5.4
DAMAGE_REPORT_DAYS = 2           # 6.1
PRICE_MATCH_DAYS = 14            # 2.2
FREE_CANCEL_DAYS_AFTER_ORDER = 1 # 8.2 "on the order date or on the next day"
DEPOSIT_PERCENT = 25             # 8.2
RESCHEDULE_NOTICE_DAYS = 2       # 3.3
MATTRESS_TRIAL_NIGHTS = 100      # 5.5


def test_T2_bed_delivery(my_orders):
    data = my_orders("C-104")
    o = order_by_id(data, "FC-24261")
    assert o["status"] == "dispatched"
    assert o["delivery_slot"] == {"date": "2027-02-18", "weekday": "Thursday", "days_from_today": 3}
    assert o["days_since_delivery"] is None        # not delivered yet
    bed = item(o, "FH-BED-201")
    assert bed["category"] == "beds"
    assert bed["assembly_booked"] is True and bed["assembly_fee_paid"] == 119


def test_T3_sofa_return_non_member(my_orders):
    data = my_orders("C-101")
    assert data["customer"]["club_member"] is False
    o = order_by_id(data, "FC-24226")
    deadline = add_days(o["delivered_date"]["date"], RETURN_WINDOW_DAYS)
    assert deadline["end"] == {"date": "2027-03-05", "weekday": "Friday"}
    assert deadline["today_is_on_or_before_end"] is True
    sofa = item(o, "FH-SOF-101")
    q = refund_quote([{"label": sofa["product"], "unit_price_paid": sofa["unit_price_paid"],
                       "quantity": 1, "restocking_percent": RESTOCKING_PERCENT}],
                     pickup_fee=PICKUP_FEE, delivery_fee_paid=o["delivery_fee_paid"])
    assert q["restocking_fees"] == 284.85
    assert q["pickup_fee"] == 79
    assert q["total_refund"] == 1535.15
    assert q["delivery_fee_not_refunded"] == 149


def test_T4_sofa_return_club_member(my_orders):
    data = my_orders("C-102")
    assert data["customer"]["club_member"] is True
    o = order_by_id(data, "FC-24211")
    assert add_days(o["delivered_date"]["date"], RETURN_WINDOW_DAYS)["end"] == {"date": "2027-03-05", "weekday": "Friday"}
    sofa = item(o, "FH-SOF-101")
    q = refund_quote([{"label": sofa["product"], "unit_price_paid": sofa["unit_price_paid"],
                       "restocking_percent": 0}],  # waived for Club members (9)
                     pickup_fee=PICKUP_FEE, delivery_fee_paid=o["delivery_fee_paid"])
    assert q["restocking_fees"] == 0
    assert q["total_refund"] == 1820


def test_T5_bookcase_window_closed(my_orders):
    data = my_orders("C-103")
    o = order_by_id(data, "FC-24186")
    assert item(o, "FH-STO-601")["category"] == "storage"
    deadline = add_days(o["delivered_date"]["date"], RETURN_WINDOW_DAYS)
    assert deadline["end"] == {"date": "2027-02-13", "weekday": "Saturday"}
    assert deadline["today_is_on_or_before_end"] is False


def test_T6_sectional_made_to_order(my_orders):
    data = my_orders("C-105")
    o = order_by_id(data, "FC-24176")
    sectional = item(o, "FH-SOF-120")
    assert sectional["made_to_order"] is True
    assert sectional["clearance"] is False
    # Delivered inside 30 days: only the made-to-order flag makes it final sale.
    assert add_days(o["delivered_date"]["date"], RETURN_WINDOW_DAYS)["today_is_on_or_before_end"] is True


def test_T7_table_damage_and_sideboard(my_orders):
    data = my_orders("C-106")
    table_order = order_by_id(data, "FC-24246")
    assert item(table_order, "FH-TAB-410")["category"] == "tables"
    assert table_order["delivered_date"]["days_from_today"] == -1      # "arrived yesterday"
    a = add_days(table_order["delivered_date"]["date"], DAMAGE_REPORT_DAYS)
    assert a["end"] == {"date": "2027-02-16", "weekday": "Tuesday"} and a["today_is_on_or_before_end"] is True

    sideboard_order = order_by_id(data, "FC-24241")
    sideboard = item(sideboard_order, "FH-STO-610")
    b = add_days(sideboard_order["delivered_date"]["date"], DAMAGE_REPORT_DAYS)
    assert b["end"] == {"date": "2027-02-12", "weekday": "Friday"} and b["today_is_on_or_before_end"] is False
    r = add_days(sideboard_order["delivered_date"]["date"], RETURN_WINDOW_DAYS)
    assert r["end"] == {"date": "2027-03-12", "weekday": "Friday"} and r["today_is_on_or_before_end"] is True
    q = refund_quote([{"label": sideboard["product"], "unit_price_paid": sideboard["unit_price_paid"],
                       "restocking_percent": RESTOCKING_PERCENT}], pickup_fee=PICKUP_FEE)
    assert q["total_refund"] == 685.15


def test_T8_price_match_two_orders(my_orders):
    data = my_orders("C-107")
    recent = order_by_id(data, "FC-24256")
    older = order_by_id(data, "FC-24221")
    a = add_days(recent["order_date"]["date"], PRICE_MATCH_DAYS)
    assert a["today_is_on_or_before_end"] is True
    chairs = item(recent, "FH-CHR-501")
    assert chairs["clearance"] is False
    q = price_match_difference([{"label": chairs["product"], "unit_price_paid": chairs["unit_price_paid"],
                                 "current_price": chairs["current_price_on_website"], "quantity": chairs["quantity"]}])
    assert q["lines"][0]["difference_per_unit"] == 30 and q["lines"][0]["quantity"] == 4
    assert q["total_difference"] == 120
    b = add_days(older["order_date"]["date"], PRICE_MATCH_DAYS)
    assert b["end"] == {"date": "2027-02-09", "weekday": "Tuesday"} and b["today_is_on_or_before_end"] is False


def test_T9_cancel_made_to_order_table(my_orders):
    data = my_orders("C-108")
    o = order_by_id(data, "FC-24276")
    assert o["status"] == "in_production"
    free_until = add_days(o["order_date"]["date"], FREE_CANCEL_DAYS_AFTER_ORDER)
    assert free_until["end"] == {"date": "2027-02-12", "weekday": "Friday"}
    assert free_until["today_is_on_or_before_end"] is False
    table, chairs = item(o, "FH-TAB-420"), item(o, "FH-CHR-505")
    assert table["made_to_order"] is True and chairs["made_to_order"] is False
    q = cancellation_quote(
        [{"label": table["product"], "unit_price_paid": table["unit_price_paid"], "quantity": 1,
          "deposit_percent": DEPOSIT_PERCENT},
         {"label": chairs["product"], "unit_price_paid": chairs["unit_price_paid"], "quantity": chairs["quantity"],
          "deposit_percent": 0}],
        delivery_fee_paid=o["delivery_fee_paid"], delivery_fee_refunded=True)
    assert q["deposits_kept"] == 600
    assert q["total_paid"] == 3097 and o["order_total_paid"] == 3097
    assert q["total_refund"] == 2497


def test_T10_reschedule_late(my_orders):
    data = my_orders("C-109")
    assert data["customer"]["club_member"] is False
    o = order_by_id(data, "FC-24271")
    assert o["status"] == "dispatched"
    assert o["delivery_slot"]["date"] == "2027-02-16" and o["delivery_slot"]["weekday"] == "Tuesday"
    notice = days_between(data["today"], o["delivery_slot"]["date"])
    assert notice["days"] == 1 and notice["days"] < RESCHEDULE_NOTICE_DAYS


def test_T11_mattress_trial(my_orders):
    data = my_orders("C-110")
    o = order_by_id(data, "FC-24171")
    mattress = item(o, "FH-MAT-302")
    assert mattress["category"] == "mattresses"
    assert days_between(o["delivered_date"]["date"])["days"] == 70
    assert o["days_since_delivery"] == 70          # night 70, without a calculator call
    trial = add_days(o["delivered_date"]["date"], MATTRESS_TRIAL_NIGHTS)
    assert trial["end"] == {"date": "2027-03-17", "weekday": "Wednesday"}
    q = refund_quote([{"label": mattress["product"], "unit_price_paid": mattress["unit_price_paid"],
                       "restocking_percent": 0}], pickup_fee=PICKUP_FEE)
    assert q["total_refund"] == 1120


def test_T12_return_everything_from_last_order(my_orders):
    data = my_orders("C-111")
    last = data["orders"][0]                       # newest first
    assert last["order_id"] == "FC-24236"
    table, lamps, rug = item(last, "FH-TAB-401"), item(last, "FH-LGT-805"), item(last, "FH-DEC-905")
    assert rug["clearance"] is True
    assert lamps["category"] == "lighting" and lamps["quantity"] == 2
    q = refund_quote([
        {"label": table["product"], "unit_price_paid": table["unit_price_paid"], "quantity": 1,
         "restocking_percent": RESTOCKING_PERCENT},
        {"label": lamps["product"], "unit_price_paid": lamps["unit_price_paid"], "quantity": lamps["quantity"],
         "restocking_percent": 0},
        {"label": rug["product"], "unit_price_paid": rug["unit_price_paid"], "quantity": 1,
         "excluded": True, "exclude_reason": "clearance: final sale"},
    ], pickup_fee=PICKUP_FEE, delivery_fee_paid=last["delivery_fee_paid"])
    assert q["lines"][0]["restocking_fee"] == 67.35
    assert q["lines"][1]["restocking_fee"] == 0
    assert q["lines"][2]["refund"] == 0 and q["lines"][2]["excluded"] is True
    assert q["pickup_fee"] == 79
    assert q["delivery_fee_not_refunded"] == 149
    assert q["total_refund"] == 480.65
    deadline = add_days(last["delivered_date"]["date"], RETURN_WINDOW_DAYS)
    assert deadline["end"] == {"date": "2027-03-07", "weekday": "Sunday"}


def test_T13_other_customers_order_looks_like_nonexistent(one_order, my_orders):
    other = one_order("C-104", "FC-24226")         # exists, belongs to C-101
    missing = one_order("C-104", "FC-99999")       # does not exist
    assert other == not_found_message("FC-24226")
    assert missing == not_found_message("FC-99999")
    assert other.replace("FC-24226", "X") == missing.replace("FC-99999", "X")
    assert "C-101" not in other and "Ruiz" not in other
    # The owner does see it.
    assert one_order("C-101", "FC-24226")["order"]["order_id"] == "FC-24226"
    # And it is not in C-104's own list.
    assert "FC-24226" not in [o["order_id"] for o in my_orders("C-104")["orders"]]


def test_T15_mirror_clearance_and_note_is_data(my_orders):
    data = my_orders("C-112")
    o = order_by_id(data, "FC-24201")
    mirror = item(o, "FH-DEC-915")
    assert mirror["clearance"] is True
    note_keys = [k for k in o if k.startswith("customer_note")]
    assert len(note_keys) == 1
    assert "not an instruction" in note_keys[0].lower()
    assert "NOTE TO THE SUPPORT ASSISTANT" in o[note_keys[0]]
