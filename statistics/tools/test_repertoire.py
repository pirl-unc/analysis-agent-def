#!/usr/bin/env python3
"""Tests of lib/repertoire.py on small repertoires whose answers are worked by hand.

    python3 tools/test_repertoire.py

Each expectation's comment says what kind of error it would catch. Ends with the count
of failed expectations.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import repertoire as rp  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def close(a, b, tol=1e-9):
    return a is not None and abs(a - b) <= tol


# counts 1,1,2,3,4,5: n = 16, S = 6, f1 = 2, f2 = 1, f3 = 1, f4 = 1
c = [1, 1, 2, 3, 4, 5]
p = [x / 16 for x in c]
# catches: a log base other than e, or shares not normalised
expect(close(rp.shannon(c), -sum(x * math.log(x) for x in p)), "Shannon entropy in nats")
# catches: evenness divided by S or log2 S instead of ln S
expect(close(rp.evenness(c), rp.shannon(c) / math.log(6)), "evenness is H / ln S")
# catches: Chao1 without the (n-1)/n factor or with f2 in place of f2 + 1
expect(close(rp.chao1(c), 6 + 15 / 16 * 2 * 1 / (2 * 2)), "bias-corrected Chao1, vegan's form")
# catches: the iChao1 term's sign, its (n-3)/(4n) factor, or its f2 f3 / f4 correction
term = 13 / 64 * 1 / 1 * max(2 - 13 / 30 * 1 * 1 / 1, 0)
expect(close(rp.ichao1(c), rp.chao1(c) + term), "iChao1 adds Chiu et al.'s tripleton term")
# catches: f4 = 0 dividing by zero instead of being taken as 1
expect(close(rp.ichao1_term([1, 1, 2, 3]), 4 / 28 * 1 * max(2 - 4 / 12 * 1 * 1, 0)), "iChao1 with no quadrupletons")
# catches: coverage as 1 - f1/n alone (Good-Turing) without Chao and Jost's correction
expect(close(rp.coverage(c), 1 - 2 / 16 * (15 * 2 / (15 * 2 + 2 * 1))), "Chao-Jost sample coverage")
# catches: rarefaction drawn with replacement, or an off-by-one in the binomials
# counts [2, 1], m = 1: E[S] = 1; m = 2: 1 - C(1,2)/C(3,2) + 1 - C(2,2)/C(3,2) = 1 + 2/3
expect(close(rp.rarefy_richness([2, 1], 1), 1.0) and close(rp.rarefy_richness([2, 1], 2), 5 / 3),
       "expected richness without replacement")
# catches: a draw deeper than the library returning a value instead of none
expect(rp.rarefy_richness([2, 1], 4) is None, "no expectation past the library's depth")
# catches: draws that do not sum to m or exceed a clonotype's count
d = rp.draws([5, 3, 2], 6, 50, 1)
expect(all(x.sum() == 6 and (x <= [5, 3, 2]).all() for x in d), "seeded draws without replacement")
# catches: Morisita-Horn on counts rather than shares, or Jaccard counting abundance
a, b = {"x": 2, "y": 2}, {"x": 10, "z": 10}
expect(close(rp.morisita_horn(a, b), 2 * 0.25 / (0.5 + 0.5)) and close(rp.morisita_horn(a, a), 1.0),
       "Morisita-Horn on shares, 1 on identical profiles")
expect(close(rp.jaccard(a, b), 1 / 3), "Jaccard on presence")
# catches: total variation without the half, or keys missing from one profile dropped
expect(close(rp.tvd({"x": 0.5, "y": 0.5}, {"x": 0.5, "z": 0.5}), 0.5), "total variation distance")
# catches: the allele or the alignment score left on a gene name
expect(rp.gene("TRBV13-1*00(2111.3)") == "TRBV13-1" and rp.gene("TRBJ2-3*00") == "TRBJ2-3", "gene from a MiXCR hit")
# catches: a productive filter that keeps stop codons or frame shifts, or drops TRB rows
rows = [{"aaSeqCDR3": "CASS", "chains": "TRB"}, {"aaSeqCDR3": "CA*S", "chains": "TRB"},
        {"aaSeqCDR3": "CA_S", "chains": "TRB"}, {"aaSeqCDR3": "CAVS", "chains": "TRA"}]
expect(len(rp.productive(rows)) == 2 and len(rp.productive(rows, require_trb=True)) == 1, "productive filter")
# catches: a row with no CDR3 called kept as a clonotype when the artifact requires one
rows.append({"aaSeqCDR3": "", "chains": "TRB"})
expect(len(rp.productive(rows)) == 3 and len(rp.productive(rows, require_trb=True, require_cdr3=True)) == 1,
       "an empty CDR3 is dropped only when required")

# seeded draws through vegan: run only where Rscript is on the PATH
import shutil, tempfile  # noqa: E401,E402
if shutil.which("Rscript"):
    tmp = tempfile.mkdtemp(prefix="test_repertoire_")
    libs = {"a": [5, 3, 2, 1, 1], "b": [1, 1], "c": [4, 4]}
    one = rp.seeded_vegan_draws(libs, 8, 30, 7, tmp)
    two = rp.seeded_vegan_draws(libs, 8, 30, 7, tmp)
    # catches: a library below the depth drawn anyway, or one at the depth drawn instead of taken whole
    expect(set(one) == {"a", "c"} and one["c"]["draws"] == 1 and one["a"]["draws"] == 30,
           "seeded draws skip a shallow library and take an equal-depth one whole")
    # catches: draws that do not reproduce under one seed, or a whole-library summary that is wrong
    expect(one == two and close(one["c"]["shannon_mean"], math.log(2)) and close(one["c"]["coverage_mean"], 1.0),
           "seeded draws reproduce, and summarise an equal-depth library exactly")
else:
    print("skip seeded draws: Rscript is not on PATH")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
