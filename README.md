# The CVS Deal System — how the ExtraBucks roll actually works

Most people clip coupons one at a time and save a few dollars. The people in
the viral haul videos do something different: they run a **system**. This repo
is that system, written down and turned into code — the method, a stacking
calculator that models a basket to the cent, and an optimizer that sequences
a week's deals so each transaction funds the next.

Everything here uses CVS's **published** coupon policy. No glitch exploits,
no duplicate accounts, no tricks — the savings come from stacking the layers
CVS itself offers, in the right order.

## The five layers (in the order they apply)

1. **Sale price** — everything computes from the sale price, not the shelf price.
2. **ExtraBucks deals** — "Buy X, get $Y ExtraBucks" pays out on the sale-price
   total, *before* your coupons come off. This is the engine of the whole
   system: a $7.99 item with a $2 coupon still earns the full $7 deal.
3. **One manufacturer digital per item** — clipped in the CVS app ("Send to
   card"). A CVS store coupon can stack on the same item too.
4. **Store threshold coupons (CRTs)** — "$4 off your entire purchase" and
   friends. These are issued to accounts that shop regularly; a dormant
   account has none. Running the cycle is what earns them.
5. **The roll** — ExtraBucks earned in one transaction can only be spent in a
   *later* one. So you split the week's deals into a sequence: early
   transactions earn, later transactions spend. Percentage-off coupons, when
   you have them, apply last.

## A real worked example (Nov 22–28, 2026 ad week)

Three transactions, sequenced by the optimizer in `engine/`:

| # | Items | Digitals | ExtraBucks in | You pay | ExtraBucks out |
|---|-------|----------|---------------|---------|----------------|
| 1 | Thayers gift set, $7.99 | −$2 | — | **$5.99** | +$7 |
| 2 | Tide 73–84 oz + Gain Fireworks, $25.98 | −$3, −$5 | $7 | **$10.98** | +$8 |
| 3 | Colgate ×2 at 2/$12 | −$5 | $7 | **$0.00** | +$6 |

**Total: $16.97 out of pocket for $45.97 of sale-priced goods, $7 ExtraBucks
left over — net cost $9.97.** Price-checked the same evening: the toothpaste
and laundry alone cost $39.30+ at Walmart/Target. The margin isn't in CVS's
prices (Target's shelf price on the beads was actually $3 *lower*) — it's in
the roll.

The seed is the only real cash: week one you pay the gaps. After that, last
week's leftover ExtraBucks seed the next run, weekly cash settles at the net,
and moneymaker deals (items that pay more ExtraBucks than they cost, like the
Thayers set at −$1.01) grow the float. ExtraBucks expire in about 30 days —
the weekly cadence is what keeps them from ever lapsing.

## Run it

```bash
python3 engine/run_tests.py     # verifies the engine against the worked example
python3 engine/packages.py      # builds the optimal sequence from the sample data
python3 examples/deal-2026-11-27.py   # the hand-built deal, modelled in the calculator
```

To use it on your own week: replace `engine/data/sample-offers.md` with your
clipped-offer list (same format — it's just the app offers copied out) and
`engine/data/adweek-2026-11-22.json` with the current ad's ExtraBucks deals,
then run `packages.py`. `tools/cvs_stack.py` models any single basket:
items, digitals, store coupons, thresholds, percent-off, ExtraBucks in/out.

## The rules that keep it legitimate (and working)

- **One ExtraCare account per person.** Multiple accounts to beat limits is
  the fastest way to lose the account and every banked ExtraBuck.
- **No overage.** A coupon's value caps at the item's price; plan on exact
  math, not on register quirks or rumored "98% rules."
- **Only buy what you'll use.** Laundry, paper, and personal care stockpile
  well. A deal on things you don't need is just spending.
- **Verify against other stores.** Some "deals" lose to Walmart or Target
  shelf prices once you check. The calculator gives you a walk-away number
  for every transaction — if the register total beats it, you can put the
  basket back.

## What's not in here

This public edition is the method and the math. Account automation (sign-in,
session handling, bulk clipping) is deliberately excluded — run the method
in your own CVS app, where clipping takes a few minutes a week once the
system has picked your deals.

MIT licensed. Built from a real account's real week: every figure in the
worked example was verified against the account's actual offers and a
same-evening competitor price check.
