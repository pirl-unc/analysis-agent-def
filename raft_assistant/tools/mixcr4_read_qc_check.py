#!/usr/bin/env python3
"""Check what procd_fqs_to_mixcr4_umi_clonotypes published for one run, with its read QC
switches on or off.

    python3 mixcr4_read_qc_check.py --mixcr4-dir DIR --qc-dir QC --label L (--expect-off | --expect-qc)

DIR is the run's published `mixcr4/` directory, QC the run's `qc_out_dir`. Under the label
it prints:

* with --expect-off: `published beyond the table and reports: none` or the files, and
  `qc directory: absent` or what it holds;
* with --expect-qc: the align report's total and aligned reads; the records in each
  exported FASTQ; `aligned reads: report N, aligned_R1 N, aligned_R2 N: match|MISMATCH`;
  `not-aligned reads: report N, not_aligned_R1 N, not_aligned_R2 N: match|MISMATCH`, where
  the report's figure is total minus aligned; `.vdjca published: yes|no`; `FastQC reports: N
  (4 expected)`; `MultiQC report: <path>` or `MultiQC report: none`;
* a last line `read QC check: as expected` or `read QC check: NOT AS EXPECTED`.

Python 3.9 and the standard library, so it runs on the release's own Python on the host.
Exit status 0 when the check could be made, whatever it found; 2 when an input is unusable.
"""
import argparse
import glob
import gzip
import json
import os
import sys


class InputError(Exception):
    """An input the check cannot use."""


def records(path):
    lines = 0
    with gzip.open(path, "rt") as fo:
        for _ in fo:
            lines += 1
    if lines % 4:
        raise InputError(f"{path}: {lines} lines, not a whole number of FASTQ records")
    return lines // 4


def one(directory, pattern):
    found = sorted(glob.glob(os.path.join(directory, pattern)))
    if len(found) != 1:
        raise InputError(f"{directory}: expected one {pattern}, found {len(found)}")
    return found[0]


def check_off(mixcr4_dir, qc_dir):
    extra = sorted(os.path.basename(p) for p in glob.glob(os.path.join(mixcr4_dir, "*"))
                   if p.endswith((".vdjca", ".fastq.gz")))
    print("published beyond the table and reports: " + (", ".join(extra) or "none"))
    held = sorted(os.listdir(qc_dir)) if os.path.isdir(qc_dir) else None
    print("qc directory: " + ("absent" if held is None else "holds " + (", ".join(held) or "nothing")))
    return not extra and not held


def check_qc(mixcr4_dir, qc_dir):
    with open(one(mixcr4_dir, "*.align.report.json"), encoding="utf8") as fo:
        report = json.load(fo)
    total, aligned = report.get("totalReadsProcessed"), report.get("aligned")
    if not isinstance(total, int) or not isinstance(aligned, int):
        raise InputError("the align report gives no totalReadsProcessed or aligned count")
    print(f"align report: {total} reads, {aligned} aligned")
    counts = {}
    for kind in ("aligned", "not_aligned"):
        for mate in ("R1", "R2"):
            path = one(mixcr4_dir, f"*.{kind}_{mate}.fastq.gz")
            counts[kind, mate] = records(path)
    good = True
    for kind, want in (("aligned", aligned), ("not_aligned", total - aligned)):
        r1, r2 = counts[kind, "R1"], counts[kind, "R2"]
        ok = r1 == r2 == want
        good &= ok
        label = "aligned" if kind == "aligned" else "not-aligned"
        print(f"{label} reads: report {want}, {kind}_R1 {r1}, {kind}_R2 {r2}: {'match' if ok else 'MISMATCH'}")
    vdjca = glob.glob(os.path.join(mixcr4_dir, "*.vdjca"))
    print(".vdjca published: " + ("yes, " + ", ".join(os.path.basename(p) for p in vdjca) if vdjca else "no"))
    good &= bool(vdjca)
    zips = glob.glob(os.path.join(qc_dir, "**", "*_fastqc.zip"), recursive=True)
    print(f"FastQC reports: {len(zips)} (4 expected)")
    good &= len(zips) == 4
    html = glob.glob(os.path.join(qc_dir, "multiqc", "multiqc_report.html"))
    print("MultiQC report: " + (html[0] if html else "none"))
    good &= bool(html)
    return good


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--mixcr4-dir", required=True)
    parser.add_argument("--qc-dir", required=True)
    parser.add_argument("--label", required=True)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--expect-off", action="store_true")
    which.add_argument("--expect-qc", action="store_true")
    args = parser.parse_args(argv)
    print(f"== read QC check, {args.label}")
    try:
        good = check_off(args.mixcr4_dir, args.qc_dir) if args.expect_off else check_qc(args.mixcr4_dir, args.qc_dir)
    except (InputError, OSError, ValueError) as err:
        print(f"mixcr4_read_qc_check: {err}", file=sys.stderr)
        return 2
    print("read QC check: " + ("as expected" if good else "NOT AS EXPECTED"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
