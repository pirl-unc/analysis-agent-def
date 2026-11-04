#!/usr/bin/env python3
"""Repertoire measures recomputed from clonotype tables, with this audit's own code.

    from repertoire import read_clones, productive, sum_by, gene, shannon, rarefy_richness
    rows = productive(read_clones(path))                      # MiXCR export rows, CDR3 filter
    nt = sum_by(rows, lambda r: r["nSeqCDR3"], "uniqueMoleculeCount")
    shannon(nt.values()), rarefy_richness(nt.values(), 151881)

The measures are the standard ones, written from their published formulas and not from
the analysis's packages:

* Shannon entropy, natural log, and Pielou evenness H / ln(S).
* Chao1, bias-corrected as vegan's `estimateR` gives it: S + (n-1)/n f1(f1-1) / (2(f2+1)).
* iChao1 (Chiu, Wang, Walther and Chao 2014): a Chao1 plus
  (n-3)/(4n) f3/f4 max(f1 - (n-3)/(2(n-1)) f2 f3 / f4, 0), with f4 taken as 1 when it is 0.
* Sample coverage (Chao and Jost 2012): 1 - f1/n ((n-1) f1 / ((n-1) f1 + 2 f2)).
* Expected richness in a draw of m without replacement (Hurlbert 1971):
  sum_i 1 - C(n - n_i, m) / C(n, m), through log-gamma.
* Random draws of m without replacement (a multivariate hypergeometric draw), seeded.
* Morisita-Horn similarity on shares, 2 sum(p q) / (sum p^2 + sum q^2), and Jaccard
  similarity on presence, |A and B| / |A or B|.
* Total variation distance, half the summed absolute difference of two share profiles.
"""
import csv
import math
from collections import defaultdict

import numpy as np


def read_clones(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def productive(rows, aa_col="aaSeqCDR3", chain_col="chains", require_trb=False, require_cdr3=False):
    """Rows whose amino acid CDR3 has no stop (`*`) or frame shift (`_`); with
    `require_trb`, also rows whose chain names TRB; with `require_cdr3`, also rows whose
    amino acid CDR3 is not empty (MiXCR 4 exports a row with no CDR3 called)."""
    out = [r for r in rows if "*" not in r[aa_col] and "_" not in r[aa_col]]
    if require_cdr3:
        out = [r for r in out if r[aa_col].strip()]
    if require_trb:
        out = [r for r in out if "TRB" in r[chain_col]]
    return out


def gene(hit):
    """The gene of a MiXCR hit, without allele or score: `TRBV13-1*00(2111.3)` -> `TRBV13-1`."""
    return hit.split("*")[0].split("(")[0].strip()


def sum_by(rows, key, count_col):
    out = defaultdict(float)
    for r in rows:
        out[key(r)] += float(r[count_col])
    return dict(out)


def _arr(counts):
    a = np.asarray([c for c in counts], dtype=float)
    return a[a > 0]


def freq_counts(counts):
    """f_k, the number of clonotypes seen exactly k times, for k = 1..4, and n."""
    a = _arr(counts)
    return {k: int(np.sum(a == k)) for k in (1, 2, 3, 4)}, float(a.sum())


def shannon(counts):
    a = _arr(counts)
    p = a / a.sum()
    return float(-(p * np.log(p)).sum())


def evenness(counts):
    a = _arr(counts)
    return shannon(a) / math.log(len(a)) if len(a) > 1 else float("nan")


def chao1(counts):
    a = _arr(counts)
    f, n = freq_counts(a)
    return len(a) + (n - 1) / n * f[1] * (f[1] - 1) / (2 * (f[2] + 1))


def ichao1_term(counts):
    """The iChao1 addition to a Chao1, from the singletons to quadrupletons."""
    f, n = freq_counts(counts)
    f4 = f[4] if f[4] > 0 else 1
    return (n - 3) / (4 * n) * f[3] / f4 * max(f[1] - (n - 3) / (2 * (n - 1)) * f[2] * f[3] / f4, 0.0)


def ichao1(counts):
    return chao1(counts) + ichao1_term(counts)


def coverage(counts):
    f, n = freq_counts(counts)
    if f[1] == 0:
        return 1.0
    return 1 - f[1] / n * ((n - 1) * f[1] / ((n - 1) * f[1] + 2 * f[2]))


def _lchoose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def rarefy_richness(counts, m):
    """Expected number of clonotypes in a draw of m without replacement; None when m > n."""
    a = _arr(counts)
    n = int(a.sum())
    if m > n:
        return None
    if m == n:
        return float(len(a))
    base = _lchoose(n, m)
    total = 0.0
    for ni in a:
        rest = n - int(ni)
        total += 1.0 if rest < m else 1.0 - math.exp(_lchoose(rest, m) - base)
    return total


def draws(counts, m, n_draws, seed):
    """`n_draws` count vectors of total m, each a draw without replacement."""
    a = _arr(counts).astype(np.int64)
    rng = np.random.default_rng(seed)
    return [rng.multivariate_hypergeometric(a, m) for _ in range(n_draws)]


def shares(counts_by_key):
    total = float(sum(counts_by_key.values()))
    return {k: v / total for k, v in counts_by_key.items()}


def morisita_horn(a, b):
    """Similarity of two {key: count} maps on their shares."""
    p, q = shares(a), shares(b)
    cross = sum(p[k] * q[k] for k in p.keys() & q.keys())
    return 2 * cross / (sum(v * v for v in p.values()) + sum(v * v for v in q.values()))


def jaccard(a, b):
    sa, sb = {k for k, v in a.items() if v > 0}, {k for k, v in b.items() if v > 0}
    return len(sa & sb) / len(sa | sb)


def tvd(p, q):
    """Total variation distance of two {key: share} profiles; a key absent from one is 0 there."""
    return 0.5 * sum(abs(p.get(k, 0.0) - q.get(k, 0.0)) for k in p.keys() | q.keys())


def seeded_vegan_draws(counts_by_library, depth, n_draws, seed, workdir):
    """Reproduce an artifact's seeded draws with lib/seeded_draws.R: `counts_by_library` is
    an ordered {library: counts} in the order the artifact loops over its libraries, and
    `workdir` a scratch folder (under /tmp) that receives one counts file per library and
    the R output; nothing in it is removed. Returns {library: {"draws", "shannon_mean",
    "shannon_sd", "chao1_mean", ..., "coverage_sd"}}."""
    import subprocess
    from pathlib import Path
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    files = []
    for lib, counts in counts_by_library.items():
        p = work / f"{lib}.txt"
        p.write_text("\n".join(str(int(c)) for c in counts) + "\n")
        files.append(str(p))
    out = work / "seeded_draws.tsv"
    script = Path(__file__).resolve().parent / "seeded_draws.R"
    r = subprocess.run(["Rscript", str(script), str(depth), str(n_draws), str(seed), str(out), *files],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"seeded_draws.R failed: {r.stderr.strip()[-500:]}")
    with open(out, newline="") as f:
        return {row["library"]: {k: float(v) for k, v in row.items() if k != "library"}
                for row in csv.DictReader(f, delimiter="\t")}
