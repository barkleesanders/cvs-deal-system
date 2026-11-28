#!/usr/bin/env python3
"""Engine tests. The headline test: the engine, fed the bundled sample
offers and the sample ad week, must reproduce the hand-built verified deal
(examples/deal-2026-11-27.py) exactly: pays $5.99 / $0.00 / $11.98, total
OOP $17.97, $8 EB left, net $9.97."""
import json, sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.dirname(__file__))
from cvs_stack import Item, Basket, evaluate
from offers import parse_offers
from matcher import match_item
from packages import build_package

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond:
        fails.append(name)

offs = parse_offers(os.path.join(os.path.dirname(__file__), "data", "sample-offers.md"))
check("offers parsed", len(offs) == 7, f"{len(offs)} offers")
check("face value $21.00", sum(o.value_cents for o in offs) == 2100,
      f"${sum(o.value_cents for o in offs)/100:.2f}")

data = json.load(open(os.path.join(os.path.dirname(__file__), "data", "adweek-2026-11-22.json")))
IDS = ["thayers-minis", "colgate-2for12", "pg-laundry-25"]
# Forced into the hand-built order, the engine must reproduce it exactly.
forced = build_package(offs, data["deals"], IDS,
                       order=["thayers-minis", "colgate-2for12", "pg-laundry-25"])
pays = [t["result"]["pay_out_of_pocket"] for t in forced["transactions"]]
check("forced order reproduces hand-built pays", pays == [599, 0, 1198], f"pays={pays}")
check("forced total OOP $17.97", forced["total_pay_cents"] == 1797, f"{forced['total_pay_cents']}")
check("forced EB left $8.00", forced["eb_left_cents"] == 800, f"{forced['eb_left_cents']}")
check("forced net $9.97", forced["net_cents"] == 997, f"{forced['net_cents']}")
# Free sequencing must be at least as good on net, and no worse out of pocket.
pkg = build_package(offs, data["deals"], IDS)
check("optimized net $9.97", pkg["net_cents"] == 997, f"{pkg['net_cents']}")
check("optimized OOP <= hand-built", pkg["total_pay_cents"] <= 1797, f"{pkg['total_pay_cents']}")

# EB cannot fund its own transaction: a lone deal with 0 starting EB pays full.
solo = build_package(offs, data["deals"], ["colgate-2for12"], start_eb_cents=0)
check("EB cannot fund own transaction",
      solo["transactions"][0]["result"]["extrabucks_used"] == 0 and
      solo["transactions"][0]["result"]["pay_out_of_pocket"] == 700,
      f"pay={solo['transactions'][0]['result']['pay_out_of_pocket']}")

# Overage cap (calculator): a $5 mfr coupon on a $3 item takes off $3, not $5.
r = evaluate(Basket(items=[Item("x", 300, mfr_coupon_cents=500)]))
check("no overage", r["mfr_off"] == 300 and r["pay_out_of_pocket"] == 0, f"mfr_off={r['mfr_off']}")

# Size exclusion: his $1 Tide offer for 27-29 oz must NOT match the 73-84 oz deal item.
tide_item = {"brand": "tide", "name": "Tide liquid 73-84oz", "price_cents": 1299,
             "qty": 1, "size_oz": 84, "spec": "73-84 oz"}
best, _ = match_item(offs, tide_item)
check("size-excluded Tide offer not matched",
      best is not None and best.value_cents == 300,
      f"matched ${best.value_cents/100:.2f}" if best else "no match")

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
