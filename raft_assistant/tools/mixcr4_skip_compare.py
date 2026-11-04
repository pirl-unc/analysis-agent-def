#!/usr/bin/env python3
"""Compare two MiXCR 4 runs of one library that differ only in the read 1 skip.

    python3 mixcr4_skip_compare.py --case preset=DIR --case skip9=DIR

Each DIR is a run's `mixcr4/` output directory: one `*.align.report.json`,
`*.refine.report.json` and `*.assemble.report.json`, and one or more `*.clones*.tsv`. MiXCR
splits the table by chain (`clones_TRB.tsv`, `clones_TRA.tsv`, ...); all of them are read,
and the totals line gives the clonotypes in each. For each case, under
its label, it prints:

* `reads: N; tag pattern matched: N (P%); aligned: N (P%); overlapped: N (P%)`;
* `not aligned: <reason> N (P%), ...` for every reason with a nonzero count;
* the read 1 position MiXCR started read 1 at, from the tag parsing report;
* `UMIs: N in, N out, N directly corrected`;
* `assembled: N reads in N clones`;
* `table: N rows, N clonotypes (CDR3 nucleotides, V, J), N reads, N molecules; by chain: ...`.

Then, across the two cases, clonotypes matched on CDR3 nucleotide sequence, best V and best
J (rows that agree on all three are summed first, since 4.7.0 assembles by the whole V-D-J
region and one CDR3 can head several rows):

* `shared clonotypes: N; only in <label>: N (N molecules); ...`;
* `shared with a different molecule count: N; largest difference: ...`;
* the ten clonotypes with most molecules in the first case, with both cases' counts.

Columns are found by name, as mixcr4_umi_check.py finds them. Python 3.9 and the standard
library, so it runs on the release's own Python on the host. Exit status 0 when the
comparison could be made, whatever it found; 2 when an input is missing or unusable.
"""
import argparse
import csv
import glob
import json
import os
import sys
from collections import OrderedDict


class InputError(Exception):
    """An input the comparison cannot use."""


def some(directory, pattern):
    found = sorted(glob.glob(os.path.join(directory, pattern)))
    if not found:
        raise InputError(f"{directory}: no {pattern}")
    return found


def one(directory, pattern):
    found = sorted(glob.glob(os.path.join(directory, pattern)))
    if len(found) != 1:
        raise InputError(f"{directory}: expected one {pattern}, found {len(found)}")
    return found[0]


def load_json(path):
    try:
        with open(path, encoding="utf8") as fo:
            return json.load(fo)
    except (OSError, ValueError) as err:
        raise InputError(f"{path}: {err}")


def pct(part, whole):
    return f"{100 * part / whole:.2f}%" if whole else "n/a"


def column(header, test, what, path):
    for i, name in enumerate(header):
        if test(name):
            return i
    raise InputError(f"{path}: no {what} column in header: {' | '.join(header)}")


def read_table(path):
    with open(path, encoding="utf8", newline="") as fo:
        rows = list(csv.reader(fo, delimiter="\t"))
    if not rows:
        raise InputError(f"{path}: empty")
    header, body = rows[0], rows[1:]
    cols = {
        "reads": column(header, lambda n: n == "readCount", "readCount", path),
        "molecules": column(header, lambda n: "Molecule" in n and "Count" in n, "molecule count", path),
        "cdr3": column(header, lambda n: n.startswith("nSeqCDR3"), "nSeqCDR3", path),
        "v": column(header, lambda n: n == "bestVHit", "bestVHit", path),
        "j": column(header, lambda n: n == "bestJHit", "bestJHit", path),
    }
    aa = next((i for i, n in enumerate(header) if n.startswith("aaSeqCDR3")), None)
    clonotypes = OrderedDict()
    for row in body:
        if not row or not "".join(row).strip():
            continue
        key = (row[cols["cdr3"]], row[cols["v"]], row[cols["j"]])
        entry = clonotypes.setdefault(key, {"reads": 0.0, "molecules": 0.0,
                                            "aa": row[aa] if aa is not None else ""})
        try:
            entry["reads"] += float(row[cols["reads"]])
            entry["molecules"] += float(row[cols["molecules"]])
        except ValueError:
            raise InputError(f"{path}: a count that is not a number in row {row[:4]}")
    return len([r for r in body if r and "".join(r).strip()]), clonotypes


def number(value):
    return f"{value:g}"


def report_case(label, directory):
    align = load_json(one(directory, "*.align.report.json"))
    refine = load_json(one(directory, "*.refine.report.json"))
    assemble = load_json(one(directory, "*.assemble.report.json"))
    rows, clonotypes, by_chain = 0, OrderedDict(), []
    for table_path in some(directory, "*.clones*.tsv"):
        n, found = read_table(table_path)
        rows += n
        clonotypes.update(found)
        chain = os.path.basename(table_path).rsplit(".clones", 1)[1].strip("_").replace(".tsv", "") or "all"
        by_chain.append(f"{chain} {len(found)}")

    total = align.get("totalReadsProcessed") or 0
    tags = align.get("tagParsingReport") or {}
    print(f"== {label}: {directory}")
    print(f"reads: {total}; tag pattern matched: {tags.get('matched', 'n/a')} "
          f"({pct(tags.get('matched', 0), tags.get('total', 0))}); "
          f"aligned: {align.get('aligned')} ({pct(align.get('aligned', 0), total)}); "
          f"overlapped: {align.get('overlapped')} ({pct(align.get('overlapped', 0), total)})")
    reasons = [(k, v) for k, v in (align.get("notAlignedReasons") or {}).items() if v]
    print("not aligned: " + (", ".join(f"{k} {v} ({pct(v, total)})" for k, v in reasons) or "none"))
    starts = find_positions(tags, "R1:Left")
    print("read 1 starts at base (0-based): " + (", ".join(f"{k} in {v}" for k, v in starts) or "not reported"))
    steps = [s for s in (refine.get("correctionReport") or {}).get("steps", []) if s.get("tagName") == "UMI"]
    if steps:
        s = steps[0]
        print(f"UMIs: {s.get('inputDiversity')} in, {s.get('outputDiversity')} out, "
              f"{s.get('directlyCorrectedDiversity')} directly corrected")
    else:
        print("UMIs: no UMI step in the refine report")
    print(f"assembled: {assemble.get('readsInClones')} reads in {assemble.get('clones')} clones")
    reads = sum(c["reads"] for c in clonotypes.values())
    molecules = sum(c["molecules"] for c in clonotypes.values())
    print(f"table: {rows} rows, {len(clonotypes)} clonotypes (CDR3 nucleotides, V, J), "
          f"{number(reads)} reads, {number(molecules)} molecules; by chain: {', '.join(by_chain)}")
    return clonotypes


def find_positions(node, key):
    """The first position distribution named `key` anywhere in the tag parsing report."""
    if isinstance(node, dict):
        dist = (node.get("positionDistributions") or {}).get(key)
        if dist:
            return sorted(((k, v) for k, v in dist.items()), key=lambda kv: -kv[1])[:3]
        for value in node.values():
            found = find_positions(value, key)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = find_positions(value, key)
            if found:
                return found
    return []


def compare(cases):
    (label_a, a), (label_b, b) = cases
    shared = [k for k in a if k in b]
    only_a = [k for k in a if k not in b]
    only_b = [k for k in b if k not in a]
    print(f"== {label_a} against {label_b}")
    print(f"shared clonotypes: {len(shared)}; "
          f"only in {label_a}: {len(only_a)} ({number(sum(a[k]['molecules'] for k in only_a))} molecules); "
          f"only in {label_b}: {len(only_b)} ({number(sum(b[k]['molecules'] for k in only_b))} molecules)")
    differ = [k for k in shared if a[k]["molecules"] != b[k]["molecules"]]
    line = f"shared with a different molecule count: {len(differ)}"
    if differ:
        k = max(differ, key=lambda k: abs(a[k]["molecules"] - b[k]["molecules"]))
        line += (f"; largest difference: {a[k]['aa'] or k[0]} {k[1]} {k[2]}, "
                 f"{number(a[k]['molecules'])} in {label_a}, {number(b[k]['molecules'])} in {label_b}")
    print(line)
    print(f"top clonotypes by molecules in {label_a}: CDR3, V, J, molecules {label_a}, molecules {label_b}")
    for k in sorted(a, key=lambda k: -a[k]["molecules"])[:10]:
        other = number(b[k]["molecules"]) if k in b else "absent"
        print(f"  {a[k]['aa'] or k[0]}\t{k[1]}\t{k[2]}\t{number(a[k]['molecules'])}\t{other}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--case", action="append", required=True, metavar="LABEL=DIR")
    args = parser.parse_args(argv)
    if len(args.case) != 2 or any("=" not in c for c in args.case):
        parser.error("give exactly two --case LABEL=DIR")
    try:
        cases = []
        for case in args.case:
            label, directory = case.split("=", 1)
            cases.append((label, report_case(label, directory)))
        compare(cases)
    except InputError as err:
        print(f"mixcr4_skip_compare: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
