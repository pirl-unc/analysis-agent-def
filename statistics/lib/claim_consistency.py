#!/usr/bin/env python3
"""The `consistency` entry (STA-M29): a count another stated claim gives about a set this claim's
evidence also holds is the count the evidence gives.

    from claim_consistency import against_claims
    f = against_claims(ROOT, [("C023", "of the 13 stop-gained records", 13, n_stop), ...])
    f["disagree"], f["unmatched"], f["observed"]

Each item names the other claim, a phrase that must occur in its current statement (whitespace
and thousands separators normalised), the number that phrase states, and the number found in the
evidence for the same set. An item whose claim is not stated, or whose phrase its statement does
not hold, is `unmatched`: no comparison was made, so the check cannot pass on it (STA-AM03).
"""
import re

from statistics_result import load_claims


def _norm(text):
    return re.sub(r"\s+", " ", re.sub(r"(?<=\d),(?=\d{3})", "", text or "")).strip()


def against_claims(project_root, items, tol=0):
    claims = load_claims(project_root)
    agree, disagree, unmatched = [], [], []
    for cid, phrase, stated, found in items:
        c = claims.get(cid)
        if not c or c.get("status") != "stated" or _norm(phrase) not in _norm(c.get("statement")):
            unmatched.append(f"{cid} '{phrase}'")
        elif abs(float(stated) - float(found)) > tol:
            disagree.append(f"{cid} states {stated} ('{phrase}'), the evidence gives {found}")
        else:
            agree.append(cid)
    parts = [f"{len(agree)} of {len(items)} counts other stated claims give about the same sets agree with the evidence"
             + (f" ({', '.join(sorted(set(agree)))})" if agree else "")]
    if disagree:
        parts.append("disagree: " + "; ".join(disagree))
    if unmatched:
        parts.append("not found in the named claim's statement, so not compared: " + "; ".join(unmatched))
    return {"disagree": bool(disagree), "unmatched": unmatched, "observed": "; ".join(parts),
            "status": "FAIL" if disagree else ("NOT_RUN" if unmatched or not items else "PASS")}
