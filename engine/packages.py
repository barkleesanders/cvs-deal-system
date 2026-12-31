#!/usr/bin/env python3
"""Build sequenced deal packages from ad deals + matched offers.

Each ad deal becomes one transaction. Because ExtraBucks earned in a
transaction is spendable only in LATER transactions, the ORDER matters:
the builder tries every sequence of the chosen deals and keeps the best by
(net cost, then out-of-pocket). A transaction's EB budget is structurally
the balance that existed before it started, so EB can never fund its own
transaction. Every transaction is evaluated with the published-policy
calculator (tools/cvs_stack.py). Basket-level digitals are modelled in the
CVS-item coupon bucket, the same convention as the hand-built deal script
(deal-2026-11-27.py).
"""
import itertools, json, sys
import os as _os
sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, _os.path.dirname(__file__))
from cvs_stack import Item, Basket, evaluate, dollars
from offers import parse_offers
from matcher import match_item

def _run_sequence(offers, ordered_deals, start_eb_cents):
    txns, eb = [], start_eb_cents
    used = set()
    for d in ordered_deals:
        items, digital_total, applied = [], 0, []
        for it in d["items"]:
            items.append(Item(it["name"], it["price_cents"] * it.get("qty", 1), sale=True))
            o, amb = match_item([x for x in offers if id(x) not in used], it)
            if o:
                used.add(id(o))
                # No overage: a coupon can take off at most the price of the
                # line it matched, so excess never spills onto other items.
                line_cents = it["price_cents"] * it.get("qty", 1)
                off = min(o.value_cents, line_cents)
                digital_total += off
                note = (f" (${o.value_cents/100:.2f} coupon, capped at the item's price)"
                        if off < o.value_cents else "")
                applied.append(f"${off/100:.2f} digital: {o.scope[:60]}{note}")
        b = Basket(items=items, cvs_item_coupons_cents=digital_total,
                   extrabucks_used_cents=eb, extrabucks_earned_cents=d["eb_earn_cents"])
        r = evaluate(b)
        eb = eb - r["extrabucks_used"] + r["extrabucks_earned"]
        txns.append({"deal": d["id"], "label": d["label"], "applied": applied, "result": r})
    total_pay = sum(t["result"]["pay_out_of_pocket"] for t in txns)
    return {"transactions": txns, "total_pay_cents": total_pay,
            "eb_left_cents": eb, "net_cents": total_pay - eb}

def build_package(offers, deals, deal_ids, start_eb_cents=0, order=None):
    chosen = [d for d in deals if d["id"] in deal_ids]
    if order:
        by_id = {d["id"]: d for d in chosen}
        return _run_sequence(offers, [by_id[i] for i in order], start_eb_cents)
    best = None
    for perm in itertools.permutations(chosen):
        pkg = _run_sequence(offers, perm, start_eb_cents)
        key = (pkg["net_cents"], pkg["total_pay_cents"])
        if best is None or key < best[0]:
            best = (key, pkg)
    return best[1]

def render(pkg):
    out = []
    for i, t in enumerate(pkg["transactions"], 1):
        out.append(f"T{i} {t['label']}")
        for a in t["applied"]:
            out.append(f"    {a}")
        out.append(f"    -> {dollars(t['result'])}")
    out.append(f"TOTAL pay ${pkg['total_pay_cents']/100:.2f} | EB left ${pkg['eb_left_cents']/100:.2f} | NET ${pkg['net_cents']/100:.2f}")
    return "\n".join(out)

if __name__ == "__main__":
    offs = parse_offers(_os.path.join(_os.path.dirname(__file__), "data", "sample-offers.md"))
    data = json.load(open(_os.path.join(_os.path.dirname(__file__), "data", "adweek-2026-11-22.json")))
    ids = sys.argv[1:] or ["thayers-minis", "colgate-2for12", "pg-laundry-25"]
    print(render(build_package(offs, data["deals"], ids)))
