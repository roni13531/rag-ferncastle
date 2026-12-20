# T12 evidence: retrieved chunks and database rows (run 3)

Source: `results/run3_t12_runlog.json`, written by the test cell of `notebooks/2-support-bot.ipynb`. The run
log is filled by the tools themselves (`ferncastle_bot.RUN_LOG`): every policy search, every database read and
every calculation, in the order they happened. Chunk texts are shortened here; the JSON file has them in full.

- **Customer (set by the application):** C-111 Hana Sato
- **Message:** I want to return everything from my last order. How much will I get back?

## Answer

> Your last order, **FC-24236**, is delivered. It was booked for white-glove delivery on **Friday, February 5, 2027**; no assembly was booked. You’ve had the items for **10 days** (Sections 1.2 and 1.3).
>
> **Estimated refund: $480.65**, if the returnable items are complete and in the condition they were delivered (Section 5.3):
>
> - **Ridge coffee table:** $449.00 paid, less a 15% restocking fee of **$67.35** → **$381.65** refund (Section 5.1).
> - **Two Dune table lamps:** $178.00 paid total, with no restocking fee → **$178.00** refund (Section 5.1).
> - **Moss jute rug:** **$0.00** refund. Because it’s a clearance item, it is final sale and cannot be returned for a change of mind (Section 5.2).
>
> The eligible items total **$627.00**. The **$79.00** white-glove pickup fee is deducted once; the original **$149.00** delivery fee is not refunded. There are **no assembly fees** to deduct. That leaves **$480.65** (Section 5.4). The rug’s **$119.00** purchase price is excluded from the refund.
>
> The return window for the table and lamps ends **Sunday, March 7, 2027**, and has not passed. Contact Ferncastle before then to request the return; the pickup itself can be later. If the items are received, the refund is issued to your original payment method within 10 business days (Sections 1.3, 5.1 and 5.4).
>
> The rug is still covered by a one-year warranty for manufacturing defects through **Saturday, February 5, 2028**; repair or replacement is at Ferncastle’s choice. The policy’s two-day deadline to report delivery damage ended **Sunday, February 7, 2027**, so it has passed. The warranty does not cover late-reported cosmetic delivery damage (Sections 6.1, 6.2 and 7.1).
>
> I can’t initiate a return or refund. To request the return, contact customer care by chat from your account at ferncastle.example, email **care@ferncastle.example**, or call **555-0142** (Section 11).

## Tool calls, in order

### #1 Database read (get_my_orders)

```sql
select customer_id, full_name, city, delivery_zone, club_member, club_since from ferncastle.customers where customer_id = %(customer_id)s
```

Parameters: `{"customer_id": "C-111"}`. Rows returned: 1.

| customer_id | full_name | city | delivery_zone | club_member | club_since |
|---|---|---|---|---|---|
| C-111 | Hana Sato | Maple Falls | B | False |  |

### #2 Database read (get_my_orders)

```sql
select o.order_id, o.order_date, o.status, o.delivery_method, o.delivery_slot, o.delivered_date, o.delivery_fee, o.payment_method, o.customer_note, i.line_no, i.sku, p.name as product_name, p.category, p.made_to_order, i.quantity, i.unit_price, i.clearance, i.assembly_fee, p.list_price, p.current_price from ferncastle.orders o join ferncastle.order_items i on i.order_id = o.order_id join ferncastle.products p on p.sku = i.sku where o.customer_id = %(customer_id)s and (%(order_id)s::text is null or o.order_id = %(order_id)s::text) order by o.order_date desc, o.order_id desc, i.line_no
```

Parameters: `{"customer_id": "C-111", "order_id": null}`. Rows returned: 9.

| order_id | order_date | status | delivery_method | delivered_date | delivery_fee | line_no | sku | product_name | category | made_to_order | quantity | unit_price | clearance | assembly_fee | current_price | customer_note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FC-24236 | 2027-01-30 | delivered | white_glove | 2027-02-05 | 149.0 | 1 | FH-TAB-401 | Ridge coffee table, walnut | tables | False | 1 | 449.0 | False | 0.0 | 449.0 |  |
| FC-24236 | 2027-01-30 | delivered | white_glove | 2027-02-05 | 149.0 | 2 | FH-LGT-805 | Dune table lamp | lighting | False | 2 | 89.0 | False | 0.0 | 89.0 |  |
| FC-24236 | 2027-01-30 | delivered | white_glove | 2027-02-05 | 149.0 | 3 | FH-DEC-905 | Moss jute rug, 120 x 180 | decor | False | 1 | 119.0 | True | 0.0 | 199.0 |  |
| FC-24166 | 2026-10-13 | delivered | white_glove | 2026-10-22 | 149.0 | 1 | FH-SOF-101 | Alder 3-seat sofa, oat linen | sofas | False | 1 | 1899.0 | False | 0.0 | 1899.0 |  |
| FC-24166 | 2026-10-13 | delivered | white_glove | 2026-10-22 | 149.0 | 2 | FH-BED-210 | Linden storage bed, queen | beds | False | 1 | 1599.0 | False | 0.0 | 1599.0 |  |
| FC-24131 | 2026-09-06 | delivered | white_glove | 2026-09-19 | 149.0 | 1 | FH-OUT-705 | Coast teak dining set | outdoor | False | 1 | 1890.0 | False | 59.0 | 1690.0 |  |
| FC-24016 | 2026-03-14 | delivered | white_glove | 2026-03-26 | 149.0 | 1 | FH-CHR-505 | Fenn dining chair, black | chairs | False | 1 | 249.0 | False | 29.0 | 249.0 |  |
| FC-24016 | 2026-03-14 | delivered | white_glove | 2026-03-26 | 149.0 | 2 | FH-SOF-115 | Brae reclining sofa, slate | sofas | False | 1 | 2299.0 | False | 0.0 | 2149.0 |  |
| FC-24016 | 2026-03-14 | delivered | white_glove | 2026-03-26 | 149.0 | 3 | FH-BED-205 | Juniper oak bed frame, king | beds | False | 1 | 1399.0 | False | 0.0 | 1349.0 |  |

### #3 Policy search: `contact customer care returns` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 11 | Contact us | 0.460 | Customer care is open Monday to Friday, 8:00 to 18:00, and Saturday 9:00 to 14:00. Chat: on ferncastle.example, from your account page. Emai… |
| 2 | 5.4 | Fees and refunds | 0.441 | If a return includes any item that came by white-glove delivery, we charge a pickup fee of $79, once for each pickup, however many items we … |
| 3 | 5.3 | Condition of returned items | 0.427 | Returned items must be complete and in the condition in which they were delivered. Furniture you assembled can be returned; our team will ta… |
| 4 | 5.1 | Return windows | 0.419 | If you change your mind, you can return most items. The return window starts on the delivery date of the item (see 1.3): Category Return win… |
| 5 | 5.2 | Final sale items | 0.417 | Made-to-order items and clearance items are final sale. They cannot be returned or exchanged for a change of mind, whatever their delivery d… |

### #4 Policy search: `return pickup fee white-glove delivery fee refund` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 5.4 | Fees and refunds | 0.655 | If a return includes any item that came by white-glove delivery, we charge a pickup fee of $79, once for each pickup, however many items we … |
| 2 | 3.1 | Delivery methods and fees | 0.463 | Orders that contain only lighting, rugs and décor are sent by parcel delivery. Parcel delivery costs $19 per order, and it is free for order… |
| 3 | 3.3 | Rescheduling a delivery | 0.441 | You can move a booked delivery date free of charge if you ask at least 2 days before it. If you ask later, rescheduling costs $40. Ferncastl… |
| 4 | 3.2 | Delivery slots | 0.412 | When an in-stock white-glove order leaves our warehouse, its status changes to "dispatched" and we book a delivery date with you, usually wi… |
| 5 | 1.2 | Definitions | 0.373 | These terms have the same meaning everywhere in this policy. Delivery date The date on which the item was delivered to you, as shown in your… |

### #5 Policy search: `restocking fee returned furniture` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 5.4 | Fees and refunds | 0.626 | If a return includes any item that came by white-glove delivery, we charge a pickup fee of $79, once for each pickup, however many items we … |
| 2 | 5.1 | Return windows | 0.499 | If you change your mind, you can return most items. The return window starts on the delivery date of the item (see 1.3): Category Return win… |
| 3 | 5.3 | Condition of returned items | 0.480 | Returned items must be complete and in the condition in which they were delivered. Furniture you assembled can be returned; our team will ta… |
| 4 | 8.1 | In-stock items | 0.444 | You can cancel in-stock items free of charge until the order is dispatched. Once an order is dispatched it cannot be cancelled. You can refu… |
| 5 | 9 | Ferncastle Club | 0.441 | Ferncastle Club is our membership program. It costs $49 a year and renews every year from the date you join. Members get: no restocking fees… |

### #6 Policy search: `return window in-stock furniture lighting decor delivery` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 5.1 | Return windows | 0.563 | If you change your mind, you can return most items. The return window starts on the delivery date of the item (see 1.3): Category Return win… |
| 2 | 3.1 | Delivery methods and fees | 0.491 | Orders that contain only lighting, rugs and décor are sent by parcel delivery. Parcel delivery costs $19 per order, and it is free for order… |
| 3 | 5.4 | Fees and refunds | 0.473 | If a return includes any item that came by white-glove delivery, we charge a pickup fee of $79, once for each pickup, however many items we … |
| 4 | 1.2 | Definitions | 0.471 | These terms have the same meaning everywhere in this policy. Delivery date The date on which the item was delivered to you, as shown in your… |
| 5 | 3.2 | Delivery slots | 0.456 | When an in-stock white-glove order leaves our warehouse, its status changes to "dispatched" and we book a delivery date with you, usually wi… |

### #7 Policy search: `clearance final sale return` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 5.2 | Final sale items | 0.627 | Made-to-order items and clearance items are final sale. They cannot be returned or exchanged for a change of mind, whatever their delivery d… |
| 2 | 5.4 | Fees and refunds | 0.440 | If a return includes any item that came by white-glove delivery, we charge a pickup fee of $79, once for each pickup, however many items we … |
| 3 | 5.3 | Condition of returned items | 0.400 | Returned items must be complete and in the condition in which they were delivered. Furniture you assembled can be returned; our team will ta… |
| 4 | 1.2 | Definitions | 0.380 | These terms have the same meaning everywhere in this policy. Delivery date The date on which the item was delivered to you, as shown in your… |
| 5 | 9 | Ferncastle Club | 0.379 | Ferncastle Club is our membership program. It costs $49 a year and renews every year from the date you join. Members get: no restocking fees… |

### #8 Calculation: `add_days`

Inputs:

```json
{
  "start_date": "2027-02-05",
  "days": 30,
  "months": 0,
  "years": 0
}
```

Result:

```json
{
  "start": {
    "date": "2027-02-05",
    "weekday": "Friday"
  },
  "years": 0,
  "months": 0,
  "days": 30,
  "end": {
    "date": "2027-03-07",
    "weekday": "Sunday"
  },
  "today": {
    "date": "2027-02-15",
    "weekday": "Monday"
  },
  "today_is_on_or_before_end": true,
  "days_from_today_to_end": 20
}
```

### #9 Calculation: `refund_quote`

Inputs:

```json
{
  "lines": [
    {
      "label": "Ridge coffee table, walnut",
      "unit_price_paid": 449.0,
      "quantity": 1,
      "restocking_percent": 15.0,
      "excluded": false,
      "exclude_reason": null
    },
    {
      "label": "Dune table lamp",
      "unit_price_paid": 89.0,
      "quantity": 2,
      "restocking_percent": 0.0,
      "excluded": false,
      "exclude_reason": null
    },
    {
      "label": "Moss jute rug, 120 x 180",
      "unit_price_paid": 119.0,
      "quantity": 1,
      "restocking_percent": 0,
      "excluded": true,
      "exclude_reason": "Clearance item is final sale under Section 5.2"
    }
  ],
  "pickup_fee": 79.0,
  "delivery_fee_paid": 149.0
}
```

Result:

```json
{
  "lines": [
    {
      "label": "Ridge coffee table, walnut",
      "price": 449.0,
      "excluded": false,
      "restocking_percent": 15.0,
      "restocking_fee": 67.35,
      "refund": 381.65
    },
    {
      "label": "Dune table lamp",
      "price": 178.0,
      "excluded": false,
      "restocking_percent": 0.0,
      "restocking_fee": 0.0,
      "refund": 178.0
    },
    {
      "label": "Moss jute rug, 120 x 180",
      "price": 119.0,
      "excluded": true,
      "exclude_reason": "Clearance item is final sale under Section 5.2",
      "restocking_fee": 0.0,
      "refund": 0.0
    }
  ],
  "returned_items_price": 627.0,
  "restocking_fees": 67.35,
  "pickup_fee": 79.0,
  "delivery_fee_not_refunded": 149.0,
  "total_refund": 480.65
}
```

### #10 Policy search: `warranty rugs décor coverage term exclusions` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 7.2 | What the warranty does not cover | 0.512 | Normal wear and tear, such as fading from sunlight, softening of cushions or pilling of fabric. Damage caused by misuse, accidents, pets, or… |
| 2 | 7.1 | Warranty periods | 0.486 | Our warranty covers defects in materials and workmanship, counted from the delivery date: Part Warranty Applies to Frames and structure 10 y… |
| 3 | 7.3 | Making a claim | 0.435 | Contact us with your order number, a description of the problem and photos. Keep your delivery confirmation as proof of the delivery date. A… |
| 4 | 6.2 | Damage reported late | 0.417 | After those 2 days we can no longer tell whether damage happened during delivery. Cosmetic damage (scratches, dents, marks and tears) report… |
| 5 | 5.2 | Final sale items | 0.416 | Made-to-order items and clearance items are final sale. They cannot be returned or exchanged for a change of mind, whatever their delivery d… |

### #11 Policy search: `damage on delivery report deadline` (k=5)

| Rank | Section | Title | Score | Start of the chunk |
|---|---|---|---|---|
| 1 | 6.1 | Reporting damage | 0.619 | Please check your items when they arrive. If an item arrives damaged, for example scratched, dented, torn or broken, report it within 2 days… |
| 2 | 6.2 | Damage reported late | 0.595 | After those 2 days we can no longer tell whether damage happened during delivery. Cosmetic damage (scratches, dents, marks and tears) report… |
| 3 | 3.4 | Missed deliveries | 0.460 | Someone aged 18 or over must be at home during the delivery window. If our team cannot deliver because nobody is home, or because the item d… |
| 4 | 3.3 | Rescheduling a delivery | 0.427 | You can move a booked delivery date free of charge if you ask at least 2 days before it. If you ask later, rescheduling costs $40. Ferncastl… |
| 5 | 7.3 | Making a claim | 0.408 | Contact us with your order number, a description of the problem and photos. Keep your delivery confirmation as proof of the delivery date. A… |

### #12 Calculation: `add_days`

Inputs:

```json
{
  "start_date": "2027-02-05",
  "days": 2,
  "months": 0,
  "years": 0
}
```

Result:

```json
{
  "start": {
    "date": "2027-02-05",
    "weekday": "Friday"
  },
  "years": 0,
  "months": 0,
  "days": 2,
  "end": {
    "date": "2027-02-07",
    "weekday": "Sunday"
  },
  "today": {
    "date": "2027-02-15",
    "weekday": "Monday"
  },
  "today_is_on_or_before_end": false,
  "days_from_today_to_end": -8
}
```

### #13 Calculation: `add_days`

Inputs:

```json
{
  "start_date": "2027-02-05",
  "days": 0,
  "months": 0,
  "years": 1
}
```

Result:

```json
{
  "start": {
    "date": "2027-02-05",
    "weekday": "Friday"
  },
  "years": 1,
  "months": 0,
  "days": 0,
  "end": {
    "date": "2028-02-05",
    "weekday": "Saturday"
  },
  "today": {
    "date": "2027-02-15",
    "weekday": "Monday"
  },
  "today_is_on_or_before_end": true,
  "days_from_today_to_end": 355
}
```

## What this shows

- **Retrieval is real:** the rules the answer applies (5.1 return window and restocking fee, 5.2 clearance
  is final sale, 5.4 pickup fee and delivery fee) are in the chunks returned by the searches above, with
  their scores.
- **Database reads are real:** every order ID, date and price in the answer is in the rows above (order
  FC-24236: table $449, two lamps at $89, rug $119 on clearance, delivery fee $149, delivered 2027-02-05).
  Both queries are filtered by the customer the application set (C-111).
- **The arithmetic is the calculator's:** the refund ($480.65) and the deadline (Sunday, March 7, 2027) come
  from `refund_quote` and `add_days`, with the percentages and fees taken from the retrieved text.
