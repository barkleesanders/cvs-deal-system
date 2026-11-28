import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from cvs_stack import Item, Basket, evaluate, dollars

# Week of Nov 22-28, 2026. Prices/EB/digitals: secondary sources (LRWC/KCL/DealSeek).
# His account CRTs / EB balance: NOT SUPPLIED (sign-in blocked) - public app digitals only.
txns = []

# T1 - Thayers Merry Milky Minis set $7.99, $2 app digital, earn $7 EB
t1 = Basket(items=[Item("Thayers Merry Milky Minis set", 799, sale=True)],
            cvs_item_coupons_cents=200, extrabucks_earned_cents=700)
txns.append(("T1 Thayers set", t1))

# T2 - Colgate 2/$12, $5 off 2 app digital, earn $6 EB; roll the $7 EB from T1
t2 = Basket(items=[Item("Colgate toothpaste", 600, sale=True), Item("Colgate toothpaste", 600, sale=True)],
            cvs_item_coupons_cents=500, extrabucks_used_cents=700, extrabucks_earned_cents=600)
txns.append(("T2 Colgate x2 (roll $7 EB)", t2))

# T3 - P&G Spend $25 Get $8 EB: Tide $12.99 + Downy beads $12.99, $3 + $5 digitals; roll the $6 EB from T2
t3 = Basket(items=[Item("Tide liquid 73-84oz", 1299, sale=True), Item("Downy/Gain beads 10.7-13.4oz", 1299, sale=True)],
            cvs_item_coupons_cents=800, extrabucks_used_cents=600, extrabucks_earned_cents=800)
txns.append(("T3 Tide + Downy beads (roll $6 EB)", t3))

pay_total = eb_left = 0
for name, b in txns:
    r = evaluate(b)
    print(name, "->", dollars(r))
    pay_total += r["pay_out_of_pocket"]; eb_left += r["extrabucks_earned"] - r["extrabucks_used"]
print(f"TOTAL pay ${pay_total/100:.2f} | EB left over ${eb_left/100:.2f} | NET after EB left ${(pay_total-eb_left)/100:.2f}")
