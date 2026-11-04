#!/usr/bin/env python3
"""Compare a MiXCR 4 clonotype table with the molecules built into the synthetic Takara pair.

    python3 mixcr4_umi_check.py --expected expected_counts.tsv --table X.clones.tsv [--label L]

`expected_counts.tsv` is written by make_takara_umi_pair.py. The table is MiXCR's
exportClones output. The script prints, under the label:

* the table's header, and its first row;
* for each built clonotype, found by its CDR3 amino acid sequence: the reads and molecules
  built, and the read count and molecule count the table gives;
* the verdict lines: `molecules as MiXCR's model predicts: N of M productive clonotypes`;
  for each clonotype built with an error read, `UMI correction, clonotype X (error base QN,
  parent of R reads): folded|not folded|other, predicted folded|not folded`, ending
  `as predicted` or `NOT AS PREDICTED` (`folded` when the table has as many molecules as
  were built, `not folded` when it has one per distinct UMI); and
  `non-productive clonotype in table: yes|no`.

The columns are found by name: the CDR3 amino acid column is the one whose name starts
with `aaSeqCDR3`, the read count `readCount`, the molecule count the column whose name
holds `Molecule` and `Count`. A table without one of them is reported, with its header.
It judges only the counts; it reads no other column. Python 3.9 and the standard library,
so it runs on the release's own Python on the host. Exit status 0 when the comparison
could be made, whatever it found; 2 when an input is unusable.
"""
import argparse
import csv
import sys


class InputError(Exception):
    """An input the check cannot use."""


def read_tsv(path):
    with open(path, encoding="utf8", newline="") as fo:
        rows = list(csv.reader(fo, delimiter="\t"))
    if not rows:
        raise InputError(f"{path}: empty")
    return rows[0], rows[1:]


def find_column(header, test, what):
    hits = [i for i, name in enumerate(header) if test(name)]
    if len(hits) != 1:
        raise InputError(f"{len(hits)} columns for the {what}; header: {' | '.join(header)}")
    return hits[0]


def compare(expected_path, table_path):
    exp_header, exp_rows = read_tsv(expected_path)
    expected = [dict(zip(exp_header, r)) for r in exp_rows]
    header, rows = read_tsv(table_path)
    aa = find_column(header, lambda n: n.startswith("aaSeqCDR3"), "CDR3 amino acid sequence")
    reads = find_column(header, lambda n: n == "readCount", "read count")
    mols = find_column(header, lambda n: "Molecule" in n and "Count" in n, "molecule count")
    by_cdr3 = {}
    for r in rows:
        by_cdr3.setdefault(r[aa], []).append(r)
    result = {"header": header, "first_row": rows[0] if rows else None, "clonotypes": []}
    for e in expected:
        found = by_cdr3.get(e["cdr3_aa"], [])
        result["clonotypes"].append({
            "clonotype": e["clonotype"], "cdr3_aa": e["cdr3_aa"], "productive": e["productive"],
            "reads_built": int(e["reads"]), "molecules_built": int(e["molecules"]),
            "umis_built": int(e["umis"]), "mixcr_molecules": int(e["mixcr_molecules"]),
            "error_parent_reads": e["error_parent_reads"], "error_quality": e["error_quality"],
            "rows": len(found),
            "read_count": sum(float(r[reads]) for r in found) if found else None,
            "molecule_count": sum(float(r[mols]) for r in found) if found else None,
        })
    return result


def verdict(result):
    productive = [c for c in result["clonotypes"] if c["productive"] == "yes"]
    match = sum(1 for c in productive if c["molecule_count"] == c["mixcr_molecules"])
    lines = [f"molecules as MiXCR's model predicts: {match} of {len(productive)} productive clonotypes"]
    for c in productive:
        if c["umis_built"] == c["molecules_built"]:
            continue
        if c["molecule_count"] == c["molecules_built"]:
            state = "folded"
        elif c["molecule_count"] == c["umis_built"]:
            state = "not folded"
        else:
            state = "other"
        predicted = "folded" if c["mixcr_molecules"] == c["molecules_built"] else "not folded"
        outcome = "as predicted" if state == predicted else "NOT AS PREDICTED"
        lines.append(f"UMI correction, clonotype {c['clonotype']} (error base Q{c['error_quality']}, parent of "
                     f"{c['error_parent_reads']} reads): {state}, predicted {predicted}, {outcome} "
                     f"({c['umis_built']} UMIs built, {c['molecules_built']} molecules, table {fmt(c['molecule_count'])})")
    nonprod = [c for c in result["clonotypes"] if c["productive"] != "yes" and c["rows"]]
    lines.append(f"non-productive clonotype in table: {'yes' if nonprod else 'no'}")
    return lines


def fmt(value):
    if value is None:
        return "absent"
    return str(int(value)) if float(value).is_integer() else str(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--expected", required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--label", default="")
    args = parser.parse_args(argv)
    try:
        result = compare(args.expected, args.table)
    except (InputError, OSError) as exc:
        print(f"cannot compare: {exc}", file=sys.stderr)
        return 2
    print(f"== {args.label} {args.table}")
    print("header: " + " | ".join(result["header"]))
    print("first row: " + (" | ".join(result["first_row"]) if result["first_row"] else "(no rows)"))
    print("clonotype\tCDR3\tproductive\treads built\tmolecules built\tUMIs built\tMiXCR predicts\t"
          "readCount\tmolecule count")
    for c in result["clonotypes"]:
        print(f"{c['clonotype']}\t{c['cdr3_aa']}\t{c['productive']}\t{c['reads_built']}\t"
              f"{c['molecules_built']}\t{c['umis_built']}\t{c['mixcr_molecules']}\t"
              f"{fmt(c['read_count'])}\t{fmt(c['molecule_count'])}")
    for line in verdict(result):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
