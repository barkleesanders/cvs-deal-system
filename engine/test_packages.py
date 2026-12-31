#!/usr/bin/env python3
"""Package-builder tests for the no-overage rule: a digital coupon matched to
an item takes off at most that line's price (price x qty), never spilling the
excess onto other items in the same transaction. Run: python3 engine/test_packages.py"""
import json, sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.dirname(__file__))
from offers import Offer, parse_offers
from packages import build_package

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond:
        fails.append(name)

def offer(value_cents, brand, scope):
    return Offer(value_cents=value_cents, scope=scope, expiry="12/31/2026",
                 brand_tokens={brand} | set(scope.lower().split()))

def item(brand, name, price_cents, qty=1):
    return {"brand": brand, "name": name, "price_cents": price_cents, "qty": qty,
            "size_oz": None, "spec": ""}

def one_deal(items, eb_earn_cents=0):
    return [{"id": "t", "label": "test basket", "eb_earn_cents": eb_earn_cents, "items": items}]

DOVE = "Save $5.00 Dove bar soap ONE Dove bar"

# The reported case: $5 coupon on a $3.00 Dove bar plus an unmatched $10.00 item.
pkg = build_package([offer(500, "dove", DOVE)],
                    one_deal([item("dove", "Dove bar", 300), item("acme", "Other item", 1000)]), ["t"])
t = pkg["transactions"][0]
check("coupon over item price takes off only the item price",
      t["result"]["cvs_item_off"] == 300, f"off={t['result']['cvs_item_off']}")
check("unmatched item is still paid in full ($10.00 to pay)",
      t["result"]["pay_out_of_pocket"] == 1000, f"pay={t['result']['pay_out_of_pocket']}")
check("applied text shows the $3.00 really applied",
      t["applied"] == ["$3.00 digital: " + DOVE + " ($5.00 coupon, capped at the item's price)"],
      f"applied={t['applied']}")

# A coupon below the item price applies in full, with the old wording.
pkg = build_package([offer(200, "dove", "Save $2.00 Dove bar")],
                    one_deal([item("dove", "Dove bar", 300), item("acme", "Other item", 1000)]), ["t"])
t = pkg["transactions"][0]
check("coupon under item price applies in full",
      t["result"]["cvs_item_off"] == 200 and t["result"]["pay_out_of_pocket"] == 1100,
      f"off={t['result']['cvs_item_off']} pay={t['result']['pay_out_of_pocket']}")
check("uncapped coupon has no capped note",
      t["applied"] == ["$2.00 digital: Save $2.00 Dove bar"], f"applied={t['applied']}")

# A coupon exactly equal to the item price is not capped.
pkg = build_package([offer(300, "dove", "Save $3.00 Dove bar")],
                    one_deal([item("dove", "Dove bar", 300), item("acme", "Other item", 1000)]), ["t"])
t = pkg["transactions"][0]
check("coupon equal to item price applies in full, no note",
      t["result"]["cvs_item_off"] == 300 and t["applied"] == ["$3.00 digital: Save $3.00 Dove bar"],
      f"off={t['result']['cvs_item_off']} applied={t['applied']}")

# The cap is the whole line: price x qty.
pkg = build_package([offer(500, "dove", DOVE)],
                    one_deal([item("dove", "Dove bar", 200, qty=2), item("acme", "Other item", 1000)]), ["t"])
t = pkg["transactions"][0]
check("cap uses price x qty for the line ($4.00 for 2 x $2.00)",
      t["result"]["cvs_item_off"] == 400 and t["result"]["pay_out_of_pocket"] == 1000
      and t["applied"][0].startswith("$4.00 digital: "),
      f"off={t['result']['cvs_item_off']} applied={t['applied']}")

# Each coupon is capped against its own line, not pooled across lines.
pkg = build_package([offer(500, "dove", DOVE), offer(100, "acme", "Save $1.00 Acme item")],
                    one_deal([item("dove", "Dove bar", 300), item("acme", "Acme item", 1000)]), ["t"])
t = pkg["transactions"][0]
check("each coupon capped on its own line",
      t["result"]["cvs_item_off"] == 400 and t["result"]["pay_out_of_pocket"] == 900,
      f"off={t['result']['cvs_item_off']} pay={t['result']['pay_out_of_pocket']}")

# The worked example must come out exactly as before.
offs = parse_offers(os.path.join(os.path.dirname(__file__), "data", "sample-offers.md"))
data = json.load(open(os.path.join(os.path.dirname(__file__), "data", "adweek-2026-11-22.json")))
IDS = ["thayers-minis", "colgate-2for12", "pg-laundry-25"]
forced = build_package(offs, data["deals"], IDS, order=IDS)
pays = [t["result"]["pay_out_of_pocket"] for t in forced["transactions"]]
check("worked example: forced pays unchanged", pays == [599, 0, 1198], f"pays={pays}")
check("worked example: forced OOP/EB/net unchanged",
      (forced["total_pay_cents"], forced["eb_left_cents"], forced["net_cents"]) == (1797, 800, 997),
      f"{forced['total_pay_cents']}/{forced['eb_left_cents']}/{forced['net_cents']}")
pkg = build_package(offs, data["deals"], IDS)
check("worked example: optimized OOP $16.97, EB $7.00, net $9.97",
      (pkg["total_pay_cents"], pkg["eb_left_cents"], pkg["net_cents"]) == (1697, 700, 997),
      f"{pkg['total_pay_cents']}/{pkg['eb_left_cents']}/{pkg['net_cents']}")
texts = [a for t in pkg["transactions"] for a in t["applied"]]
check("worked example: applied amounts are the full face values, uncapped",
      [a.split(" digital:")[0] for a in texts] == ["$2.00", "$3.00", "$5.00", "$5.00"]
      and not any("capped" in a for a in texts), f"applied={texts}")

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
