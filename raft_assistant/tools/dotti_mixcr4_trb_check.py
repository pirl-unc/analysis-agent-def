#!/usr/bin/env python3
"""Check what the Dotti MiXCR 4 production run published, library by library.

    python3 dotti_mixcr4_trb_check.py --outputs DIR --manifest TSV

DIR is the RAFT project's `outputs/`; TSV the manifest the run read. For each manifest row it
looks in `samples/<Dataset>/<Patient_Name>/<Run_Name>/mixcr4/` and `qc/<Dataset>/<Patient_Name>/
<Run_Name>/`, and prints under `== <Patient_Name>`:

* the align report's total and aligned reads, and whether the exported aligned and not-aligned
  pairs add up to them (`match` or `MISMATCH`), as tools/mixcr4_read_qc_check.py does;
* `.vdjca published: yes|no`, `FastQC reports: N (4 expected)`;
* the rows of each clonotype table (`*.clones*.tsv`).

Then, once: `libraries: N of M published` and `MultiQC report: <path>` or `none`, and a last
line `production check: as expected` or `production check: NOT AS EXPECTED`.

Python 3.9 and the standard library, so it runs on the release's own Python on the host.
Exit status 0 when the check could be made, whatever it found; 2 when an input is unusable.
Written by the RAFT assistant on 2026-10-27; tested in tests/test_dotti_mixcr4_trb_check.py.
"""
import argparse
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mixcr4_read_qc_check import InputError, one, records  # noqa: E402


def check_library(mixcr4_dir, qc_dir):
    with open(one(mixcr4_dir, "*.align.report.json"), encoding="utf8") as fo:
        report = json.load(fo)
    total, aligned = report.get("totalReadsProcessed"), report.get("aligned")
    if not isinstance(total, int) or not isinstance(aligned, int):
        raise InputError(f"{mixcr4_dir}: the align report gives no totalReadsProcessed or aligned count")
    print(f"align report: {total} reads, {aligned} aligned")
    good = True
    for kind, want in (("aligned", aligned), ("not_aligned", total - aligned)):
        r1 = records(one(mixcr4_dir, f"*.{kind}_R1.fastq.gz"))
        r2 = records(one(mixcr4_dir, f"*.{kind}_R2.fastq.gz"))
        ok = r1 == r2 == want
        good &= ok
        label = kind.replace("_", "-")
        print(f"{label} reads: report {want}, {kind}_R1 {r1}, {kind}_R2 {r2}: {'match' if ok else 'MISMATCH'}")
    vdjca = glob.glob(os.path.join(mixcr4_dir, "*.vdjca"))
    print(".vdjca published: " + ("yes" if vdjca else "no"))
    good &= bool(vdjca)
    zips = glob.glob(os.path.join(qc_dir, "**", "*_fastqc.zip"), recursive=True)
    print(f"FastQC reports: {len(zips)} (4 expected)")
    good &= len(zips) == 4
    tables = sorted(glob.glob(os.path.join(mixcr4_dir, "*.clones*.tsv")))
    if not tables:
        print("clonotype tables: none")
        good = False
    for table in tables:
        with open(table, encoding="utf8") as fo:
            rows = sum(1 for _ in fo) - 1
        print(f"{os.path.basename(table)}: {rows} clonotypes")
    return good


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--outputs", required=True)
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args(argv)
    try:
        with open(args.manifest, encoding="utf8") as fo:
            rows = list(csv.DictReader(fo, delimiter="\t"))
        if not rows:
            raise InputError(f"{args.manifest}: no rows")
        good, published = True, 0
        for row in rows:
            parts = (row["Dataset"], row["Patient_Name"], row["Run_Name"])
            print(f"== {row['Patient_Name']}")
            mixcr4_dir = os.path.join(args.outputs, "samples", *parts, "mixcr4")
            if not os.path.isdir(mixcr4_dir):
                print(f"not published: {mixcr4_dir}")
                good = False
                continue
            published += 1
            good &= check_library(mixcr4_dir, os.path.join(args.outputs, "qc", *parts))
        print(f"libraries: {published} of {len(rows)} published")
        html = os.path.join(args.outputs, "qc", "multiqc", "multiqc_report.html")
        print("MultiQC report: " + (html if os.path.isfile(html) else "none"))
        good &= os.path.isfile(html) and published == len(rows)
    except (InputError, OSError, KeyError, ValueError) as err:
        print(f"dotti_mixcr4_trb_check: {err}", file=sys.stderr)
        return 2
    print("production check: " + ("as expected" if good else "NOT AS EXPECTED"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
