"""Claim-id parsing (D13).

Parent:  C1009882          -> base 1009882, extension 0
Child:   1009882/3         -> base 1009882, extension 3, parent C1009882
Tolerated noise: stray spaces, lower-case 'c', a 'C' prefix on a child ('C1009882/3').

Examples (checked in src/checks/check_clean.py):
>>> parse_claim_id(" c1009882 ")["claim_id"]
'C1009882'
>>> parse_claim_id("1009882 / 3")["parent_claim_id"]
'C1009882'
"""
import re

_PATTERN = re.compile(r"^C?(\d+)(?:/(\d+))?$")


def parse_claim_id(raw):
    """Return dict(claim_id, base_digits, ext_no, is_child, parent_claim_id, valid)."""
    s = re.sub(r"\s+", "", str(raw)).upper()
    m = _PATTERN.match(s)
    if not m:
        return {"claim_id": s, "base_digits": "", "ext_no": 0, "is_child": False,
                "parent_claim_id": "", "valid": False}
    digits, ext = m.group(1), m.group(2)
    if ext is None:
        return {"claim_id": "C" + digits, "base_digits": digits, "ext_no": 0, "is_child": False,
                "parent_claim_id": "", "valid": True}
    return {"claim_id": "%s/%d" % (digits, int(ext)), "base_digits": digits, "ext_no": int(ext),
            "is_child": True, "parent_claim_id": "C" + digits, "valid": True}
