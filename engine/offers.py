#!/usr/bin/env python3
"""Parse the compact offer list from a live-coupons pull file into structured offers.

Input format (one offer per line, from the ExtraCare pull):
  Save $2.00 | Save $2.00 Finish ... | Exp 12/26/2026MFR | MFR | Send to card (unclipped)
The value may sit in the first or second pipe segment ("Expiring soon | ..." rows).
"""
import re
from dataclasses import dataclass, field

SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(oz|ct|lb|ml)\b", re.I)
SINGLE_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(oz|ct)\b", re.I)
WORD_QTY = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5, "SIX": 6,
            "SEVEN": 7, "EIGHT": 8, "NINE": 9, "TEN": 10, "ELEVEN": 11, "TWELVE": 12}
# A required quantity is a written number ONE..TWELVE followed by the same
# count in brackets ("any SIX (6) Dove bars"). The count is read from the
# brackets. A bare number or a package size ("73-84 oz", "240 ct") never
# matches, because it has no written number and no "(N)" right after one.
QTY_RE = re.compile(r"\b(" + "|".join(sorted(WORD_QTY, key=len, reverse=True)) +
                    r")\s*\(\s*(\d{1,2})\s*\)", re.I)
STOP = {"save", "off", "on", "any", "one", "two", "the", "or", "and", "excludes", "exp", "mfr"}

@dataclass
class Offer:
    value_cents: int
    scope: str
    expiry: str
    otype: str = "MFR"
    clipped: bool = False
    brand_tokens: set = field(default_factory=set)
    size_ranges: list = field(default_factory=list)   # [(lo, hi, unit)]
    qty_required: int = 1

    def __repr__(self):
        return f"Offer(${self.value_cents/100:.2f} {sorted(self.brand_tokens)} exp {self.expiry})"

def _tokens(text):
    words = re.findall(r"[A-Za-z][A-Za-z'®™.-]*", text)
    out = set()
    for w in words:
        lw = w.lower().strip("®™.")
        if len(lw) >= 3 and lw not in STOP:
            out.add(lw)
    return out

def parse_offers(path):
    lines = open(path).read().splitlines()
    start = next(i for i, l in enumerate(lines) if "Compact offer list" in l)
    offers = []
    for l in lines[start + 1:]:
        if l.startswith("--- OFFER"):
            break
        if "|" not in l or "Send to card" not in l and "On card" not in l:
            continue
        segs = [s.strip() for s in l.split("|")]
        m = None
        for s in segs[:2]:
            m = re.search(r"\$(\d+\.\d\d)", s)
            if m:
                break
        if not m:
            continue
        scope = max(segs, key=len)
        exp = ""
        for s in segs:
            em = re.search(r"Exp\s*(\d\d/\d\d/\d\d\d\d)", s)
            if em:
                exp = em.group(1)
        # Match features come from the MAIN clause only: everything from
        # "excludes"/"excl." on is a list of what the offer is NOT for
        # (e.g. the correct Tide offer's text names Tide EVO as excluded).
        head = re.split(r"\(?\s*excl(?:udes?|uding)\b", scope, flags=re.I)[0]
        size_ranges = [(float(a), float(b), u.lower()) for a, b, u in SIZE_RE.findall(head)]
        qty = 1
        qm = QTY_RE.search(head)
        if qm:
            qty = int(qm.group(2))
        offers.append(Offer(
            value_cents=int(round(float(m.group(1)) * 100)),
            scope=scope, expiry=exp,
            otype="MFR" if "MFR" in l else "CVS",
            clipped=("On card" in l and "Send to card" not in l),
            brand_tokens=_tokens(head), size_ranges=size_ranges, qty_required=qty))
    return offers

if __name__ == "__main__":
    import sys
    offs = parse_offers(sys.argv[1])
    print(f"{len(offs)} offers, face value ${sum(o.value_cents for o in offs)/100:.2f}")
