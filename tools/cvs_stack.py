#!/usr/bin/env python3
"""
CVS deal-stacking calculator — models PUBLISHED CVS coupon policy only.

Rules encoded (source: CVS Coupon Policy, cvs.com/extracare-cvs/couponpolicy,
researched 2026-11-27; secondary practice labelled as such):
  1. One manufacturer coupon per item. Its value is capped at the item price
     (no overage at the register — excess is lost).
  2. CVS store coupons / CRTs stack with a manufacturer coupon on the same item.
  3. Threshold coupons are ADDITIVE: two $3-off-$15 need a $30+ qualifying
     subtotal. Thresholds are evaluated on the pre-coupon qualifying subtotal
     (secondary practice, not stated on the current official policy page —
     flagged in output).
  4. Percent-off coupons apply LAST (official: "percent-off coupons generally
     will be applied last") and generally NOT on sale/promo items.
  5. ExtraBucks are tender on a LATER transaction, usable on almost anything
     not excluded and not already discounted to $0. Rolling = spend earned
     ExtraBucks in the next transaction.
  6. A "moneymaker" is only possible via ExtraBucks EARNED or a third-party
     rebate — never via register overage.

All money is integer cents. No glitch, multi-account, reuse, or resale logic —
those are prohibited by CVS policy and deliberately not modelled.
"""
from dataclasses import dataclass, field

@dataclass
class Item:
    name: str
    price_cents: int          # sale/ad price actually charged
    regular_cents: int = 0    # for savings reporting only
    sale: bool = False        # sale/promo price -> %-off generally cannot apply
    mfr_coupon_cents: int = 0 # at most ONE mfr coupon per item

@dataclass
class Basket:
    items: list
    cvs_item_coupons_cents: int = 0      # item/category CVS coupons (CRTs)
    threshold_coupons: list = field(default_factory=list)  # [(off_cents, threshold_cents)]
    percent_off: int = 0                 # e.g. 40 for 40%; applied last, non-sale items only
    extrabucks_used_cents: int = 0       # rolled in from a prior transaction
    extrabucks_earned_cents: int = 0     # earned by this basket's ad deal
    rebate_cents: int = 0                # third-party rebate (Ibotta etc.), post-purchase

def evaluate(b: Basket) -> dict:
    subtotal = sum(i.price_cents for i in b.items)
    regular = sum(i.regular_cents or i.price_cents for i in b.items)

    # Thresholds: additive, evaluated on pre-coupon subtotal.
    thr_off = 0
    thr_notes = []
    remaining_threshold_basis = subtotal
    for off, thr in sorted(b.threshold_coupons, key=lambda t: -t[1]):
        if remaining_threshold_basis >= thr:
            thr_off += off
            remaining_threshold_basis -= thr
        else:
            thr_notes.append(f"threshold ${thr/100:.2f} NOT met by remaining ${remaining_threshold_basis/100:.2f}")

    # Manufacturer coupons: one per item, capped at item price (no overage).
    mfr_off = sum(min(i.mfr_coupon_cents, i.price_cents) for i in b.items)

    # CVS item coupons + thresholds + mfr cannot take the basket below $0.
    fixed_off = min(mfr_off + b.cvs_item_coupons_cents + thr_off, subtotal)
    after_fixed = subtotal - fixed_off

    # ExtraBucks used as tender, but not on value already at $0.
    eb_used = min(b.extrabucks_used_cents, after_fixed)
    after_eb = after_fixed - eb_used

    # Percent-off LAST, only on the non-sale portion (approximated pro-rata
    # by the non-sale items' share of the subtotal).
    nonsale = sum(i.price_cents for i in b.items if not i.sale)
    pct_base = int(after_eb * (nonsale / subtotal)) if subtotal else 0
    pct_off = int(round(pct_base * b.percent_off / 100)) if b.percent_off else 0

    pay = after_eb - pct_off
    net = pay - b.extrabucks_earned_cents - b.rebate_cents
    return {
        "subtotal": subtotal, "regular": regular,
        "mfr_off": mfr_off, "cvs_item_off": b.cvs_item_coupons_cents,
        "threshold_off": thr_off, "threshold_notes": thr_notes,
        "extrabucks_used": eb_used, "percent_off_applied": pct_off,
        "pay_out_of_pocket": pay,
        "extrabucks_earned": b.extrabucks_earned_cents,
        "rebate": b.rebate_cents,
        "net_cost": net,
        "effective_pct_off_regular": round(100 * (1 - max(net, 0) / regular), 1) if regular else 0.0,
        "notes": ["Threshold eligibility uses the pre-coupon subtotal (secondary practice; not stated on the current official CVS policy page)."],
    }

def dollars(d: dict) -> str:
    f = lambda k: f"${d[k]/100:.2f}"
    return (f"subtotal {f('subtotal')} (reg {f('regular')}) | mfr -{f('mfr_off')} "
            f"cvs -{f('cvs_item_off')} thr -{f('threshold_off')} EBused -{f('extrabucks_used')} "
            f"%-off -{f('percent_off_applied')} | PAY {f('pay_out_of_pocket')} "
            f"earn EB {f('extrabucks_earned')} rebate {f('rebate')} | NET {f('net_cost')} "
            f"({d['effective_pct_off_regular']}% off regular)")

if __name__ == "__main__":
    # Worked Example 1 (KCL): 3x Crest mouthwash $3.99, $5/3 digital, $2/$12 CRT, get $5 EB
    ex1 = Basket(items=[Item("Crest mouthwash", 399, 549, sale=True, mfr_coupon_cents=0)] * 1 +
                       [Item("Crest mouthwash", 399, 549, sale=True) for _ in range(2)],
                 cvs_item_coupons_cents=0, threshold_coupons=[(200, 1200)],
                 extrabucks_earned_cents=500)
    # $5 off 3 is a basket-level digital: model as cvs_item coupon for the demo
    ex1.cvs_item_coupons_cents = 500
    print("EX1", dollars(evaluate(ex1)))
    # Worked Example 2 T2 (Slickdeals roll): 2x Nivea $5.49, pay with $10 EB, earn $7 EB
    ex2 = Basket(items=[Item("Nivea body wash", 549) for _ in range(2)],
                 extrabucks_used_cents=1000, extrabucks_earned_cents=700)
    print("EX2-T2", dollars(evaluate(ex2)))
