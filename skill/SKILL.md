---
name: cvs_deals_public
description: The CVS ExtraBucks deal system — how stacking works under CVS's published coupon policy, how to model a basket to the cent, and how to sequence a week's deals so ExtraBucks roll from one transaction into the next. Use when someone asks how CVS couponing works, wants a CVS deal evaluated, or wants a weekly deal plan built.
---

# CVS Deal System (public edition)

## The model

A CVS basket resolves in this order — never quote a "deal" until all five
layers are accounted for:

1. **Sale prices** are the base. ExtraBucks deals and thresholds evaluate
   against sale-price totals.
2. **ExtraBucks deals** ("buy X get $Y", "spend $Z get $Y") pay out on the
   pre-coupon sale total. Manufacturer coupons do NOT reduce the earn basis.
3. **Coupons**: one manufacturer coupon per item; a CVS store coupon may
   stack on the same item. No overage — a coupon's applied value caps at the
   item's price. Threshold coupons are additive: two "$3 off $15" coupons
   need a $30+ qualifying total.
4. **ExtraBucks are tender on a LATER transaction.** They never fund the
   transaction that earns them. Splitting a week into sequenced transactions
   is therefore structural, not a trick.
5. **Percent-off coupons apply last**, after dollar coupons and ExtraBucks,
   and generally do not apply to sale/promo-priced items.

ExtraBucks expire ~30 days after issue. Balances seed the next cycle.

## Evaluating a deal

- Model it with integer cents (see `tools/cvs_stack.py`): pay, ExtraBucks
  earned, ExtraBucks used, net = pay − ExtraBucks left over.
- If a price or term was not supplied, mark it NOT SUPPLIED — never invent a
  regular price to manufacture a "% saved" figure.
- The walk-away price for a transaction is the modelled pay figure.
- Always sanity-check the "deal" against at least one other retailer's shelf
  price for the same items. CVS shelf prices sometimes lose; the stack has
  to win on net, not on vibes.

## Building a week

1. List the ad's ExtraBucks deals (limit 1 per household unless stated).
2. Intersect with the account's clipped digitals: brand must match, size
   ranges must contain the item's size, quantity gates ("on TWO") must be
   met by the deal quantity. Match on the offer's main clause only — text
   after "excludes" describes what does NOT qualify.
3. Sequence: try orderings so ExtraBucks earned early fund later
   transactions; rank by net, then by cash out of pocket. (`engine/` does
   this exhaustively for a handful of deals.)
4. Present each transaction separately: items, digitals, ExtraBucks in/out,
   pay, walk-away pay — plus week totals.

## Guardrails (published policy, not preference)

- One ExtraCare account per person; no duplicate accounts to exceed limits.
- No counterfeit coupons, no reusing a coupon, no resale/commercial use,
  no exploiting system glitches. Violations forfeit the account and every
  banked ExtraBuck.
- Treat register folklore (e.g. a "98% rule" for thresholds) as folklore:
  never plan a basket that only works if the register is lenient.
- Prices and deal terms from deal blogs are secondary — verify at the shelf
  or in the app before committing.
