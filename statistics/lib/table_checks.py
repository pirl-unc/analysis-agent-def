#!/usr/bin/env python3
"""The Python side of what lib/statistics_checks.R gives an R script: a comparison table
of stated numbers against the values found in the evidence, at the statement's
precision, written as a TSV the `numbers` check cites.

    from table_checks import Comparisons
    cmp = Comparisons(HERE)                      # HERE = the claim's verification/ directory
    cmp.agree("cells in Input", 620, found, digits=0, source="A10 summary.tsv")
    cmp.agree("padj", 1.5e-9, found, tol=0.05e-9, source="A21 data.csv")
    path = cmp.write()                           # "verification/numbers_vs_evidence.tsv"
    cmp.summary()                                # "n of m stated numbers found ...; differing: ..."
    cmp.all_agree()

`digits` compares at that many decimal places (the rounding the statement uses); `tol`
compares within an absolute tolerance instead.
"""
import csv
from pathlib import Path


class Comparisons:
    def __init__(self, here):
        self.here = Path(here)
        self.rows = []

    def agree(self, quantity, stated, found, digits=None, tol=None, source=""):
        if digits is None and tol is None:
            raise ValueError("agree(): give the statement's precision, `digits` or `tol`")
        if found is None:
            ok = False
        elif tol is not None:
            ok = abs(float(found) - float(stated)) <= tol
        else:
            ok = abs(round(float(found), digits) - float(stated)) < 1e-9 or abs(float(found) - float(stated)) <= 0.5 * 10 ** (-digits) + 1e-12
        self.rows.append(dict(quantity=quantity, stated=stated, found=(None if found is None else round(float(found), 7)),
                              precision=(f"+/-{tol}" if tol is not None else f"{digits} dp"), agrees=ok, source=source))
        return ok

    def all_agree(self, rows=None):
        return all(r["agrees"] for r in (rows if rows is not None else self.rows))

    def summary(self, rows=None):
        rows = rows if rows is not None else self.rows
        bad = [r for r in rows if not r["agrees"]]
        s = f"{sum(r['agrees'] for r in rows)} of {len(rows)} stated numbers found in the evidence at the statement's precision"
        if bad:
            s += "; differing: " + "; ".join(f"{r['quantity']} stated {r['stated']}, found {r['found']}" for r in bad)
        return s

    def write(self, name="numbers_vs_evidence.tsv"):
        with open(self.here / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["quantity", "stated", "found", "precision", "agrees", "source"], delimiter="\t")
            w.writeheader()
            w.writerows(self.rows)
        return f"verification/{name}"
