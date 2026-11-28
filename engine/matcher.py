#!/usr/bin/env python3
"""Match parsed offers to ad-deal items.

Rules: the item's brand must be one of the offer's brand tokens; if the offer
carries size ranges (oz), the item's size must fall inside one of them — an
offer written for a different size does NOT match. Quantity-gated offers
("on TWO (2)") only match when the deal buys at least that many of the item.
Ambiguity (two offers tied for best on one item) is flagged, never guessed.
"""
from offers import Offer

def _size_ok(offer, item):
    if not offer.size_ranges:
        return True
    sz = item.get("size_oz")
    if sz is None:
        return False
    return any(lo - 0.01 <= sz <= hi + 0.01 for lo, hi, u in offer.size_ranges if u == "oz")

def match_item(offers, item):
    """Return (best_offer_or_None, ambiguous_bool)."""
    brand = item["brand"].lower()
    cands = []
    for o in offers:
        if brand not in o.brand_tokens:
            continue
        # product-word overlap beyond brand (e.g. fireworks, pods) when the
        # offer names a sub-product the item does not carry -> skip
        spec_words = set(item.get("spec", "").lower().split())
        sub = {"fireworks", "pods", "flings", "sheets", "rinse", "evo", "simply", "purclean"}
        named = sub & o.brand_tokens
        if named and not (named & spec_words) and not (named & {item["name"].lower()}):
            if not any(n in item["name"].lower() for n in named):
                continue
        if not _size_ok(o, item):
            continue
        if o.qty_required > item.get("qty", 1):
            continue
        cands.append(o)
    if not cands:
        return None, False
    cands.sort(key=lambda o: -o.value_cents)
    best = cands[0]
    ambiguous = len(cands) > 1 and cands[1].value_cents == best.value_cents
    return best, ambiguous

if __name__ == "__main__":
    import json, sys
    from offers import parse_offers
    offs = parse_offers(sys.argv[1])
    deals = json.load(open(sys.argv[2]))["deals"]
    for d in deals:
        for it in d["items"]:
            o, amb = match_item(offs, it)
            print(d["id"], it["name"], "->", o, "AMBIGUOUS" if amb else "")
