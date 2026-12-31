#!/usr/bin/env python3
"""Offer-parser tests for written quantities ("on any SIX (6) Dove bars").
Run directly: python3 engine/test_offers.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from offers import parse_offers, WORD_QTY
from matcher import match_item

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond:
        fails.append(name)

def parse_lines(scopes):
    """Write one offer row per scope into a temp pull file and parse it."""
    rows = ["### Compact offer list (value | scope | expiry | type | state)"]
    for s in scopes:
        rows.append(f"Save $3.00 | {s} | Exp 12/26/2026MFR | MFR | Send to card (unclipped)")
    fd, path = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w") as f:
        f.write("\n".join(rows) + "\n")
    try:
        return parse_offers(path)
    finally:
        os.remove(path)

def dove(qty):
    return {"brand": "dove", "name": "Dove bar", "price_cents": 199, "qty": qty, "spec": ""}

# Every written number ONE through TWELVE reads its bracketed count.
words = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX",
         "SEVEN", "EIGHT", "NINE", "TEN", "ELEVEN", "TWELVE"]
check("WORD_QTY covers ONE..TWELVE",
      [WORD_QTY[w] for w in words] == list(range(1, 13)), f"{sorted(WORD_QTY.items(), key=lambda kv: kv[1])}")
offs = parse_lines([f"Save $3.00 Dove Bar on any {w} ({n}) Dove bars"
                    for n, w in enumerate(words, 1)])
got = [o.qty_required for o in offs]
check("ONE..TWELVE read from brackets", got == list(range(1, 13)), f"got={got}")

# The reported coupon: SIX (6) needs six bars.
six = parse_lines(["Save $3.00 Dove Bar on any SIX (6) Dove bars"])
check("SIX (6) gives qty_required 6", six[0].qty_required == 6, f"{six[0].qty_required}")
best, _ = match_item(six, dove(1))
check("SIX (6) does not match a purchase of 1", best is None, f"matched {best}")
best, _ = match_item(six, dove(5))
check("SIX (6) does not match a purchase of 5", best is None, f"matched {best}")
best, _ = match_item(six, dove(6))
check("SIX (6) matches a purchase of 6", best is not None and best.value_cents == 300, f"matched {best}")

# Case and spacing do not change the count.
low = parse_lines(["Save $3.00 Dove Bar on any eight( 8 ) Dove bars"])
check("lower case and inner spaces read", low[0].qty_required == 8, f"{low[0].qty_required}")

# Package sizes are never a quantity.
sizes = parse_lines([
    "Save $3.00 Tide Laundry Detergent ONE Tide Laundry Detergent 73-84 oz",
    "Save $2.00 Gain Fabric Enhancer ONE Gain Sheets 240 ct",
    "Save $2.00 Gain Fabric Enhancer on any TWO (2) Gain Sheets 240 ct",
    "Save $2.00 Tide Laundry Detergent ONE (84 oz) Tide Laundry Detergent",
    "Save $2.00 Gain Fabric Enhancer on any NINE Gain Sheets (240 ct)",
])
got = [o.qty_required for o in sizes]
check("73-84 oz is not a quantity", got[0] == 1, f"{got[0]}")
check("240 ct is not a quantity", got[1] == 1, f"{got[1]}")
check("TWO (2) with 240 ct reads 2", got[2] == 2, f"{got[2]}")
check("ONE (84 oz) is not a quantity of 84", got[3] == 1, f"{got[3]}")
check("bare NINE before (240 ct) is not a quantity", got[4] == 1, f"{got[4]}")

# A number inside the excludes clause is not the required quantity.
excl = parse_lines(["Save $3.00 Dove Bar on any TWO (2) Dove bars (excludes SIX (6) packs)"])
check("excludes clause does not set quantity", excl[0].qty_required == 2, f"{excl[0].qty_required}")

# The bundled sample still reads as before.
sample = parse_offers(os.path.join(os.path.dirname(__file__), "data", "sample-offers.md"))
got = [o.qty_required for o in sample]
check("sample offers quantities unchanged", got == [1, 2, 1, 1, 1, 1, 1], f"got={got}")

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
