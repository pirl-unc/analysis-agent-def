#!/usr/bin/env python3
"""Read a finished lens_01 run on v0.1.5 and say, sign by sign, whether it ran as it should.

The signs are the ones docs/Hess_DH82_Neoantigen_2026.md gives for the first v0.1.5 run of
Hess_DH82_Neoantigen_2026 ("The first v0.1.5 run of lens_01: the recipe"): the run ended OK; only
the four expected tasks failed (both viral STAR indexes, both STAR-Fusion tasks); the tumour-variant
merge was skipped for both clones and no bcftools_view or blastp task exists; the expression
filters kept 86, 40, 87 and 40 positions; the variant transcript step built its tumour and normal
sequences (77, 78, 34 and 34 pairs, as on extravagant_faraday's inputs); the SNV and indel peptide
steps ran; the self-antigen read count keeps 60 and 122 pairs of 49d67e8617a90d0, among them the 1
and 6 that the 5' UTR offset keeps, with a median read share of about 0.95; each MHCflurry table holds more identifiers than silly_kirch's
three and two, all of them self antigens; the uncut pair table is a regular file with as many rows;
the agretopicity counterparts' MHCflurry table is published in mhcflurry/agretopicity_counterparts/,
apart from the main table (v0.1.6, mhcflurry d290344); the report stage ran; each clone's star_alignments/ holds its four files as hard links to the
task's own; no publish failed with "Invalid cross-device link"; and the provenance capture of the
run exists.

    python3 tools/lens01_v015_signs.py RUN_DIR [--project lens_01] [--run NAME]

RUN_DIR is the RAFT run directory (the one holding projects/, imgs/, shared/). The run is the last
line of projects/<project>/logs/.nextflow/history unless --run names another. Its trace is the
newest logs/trace-*.txt, its log logs/.nextflow.log and its published files outputs/, unless
--trace, --log and --outputs name others. Those defaults belong to the last run, so for an earlier
run name its own (an outputs.<run>/ copy, a rotated .nextflow.log.N); the check prints a `note`
line when --run names an earlier run without all three. Prints one line per sign, `right`, `WRONG` or `not yet`, then
`N wrong, M not yet`, and exits 1 if anything is wrong. Reads only; writes nothing. Standard
library only; runs under Python 3.9 (the host's) and later.
"""
import argparse
import csv
import glob
import os
import re
import statistics
import sys

DATASET = "Hess_DH82_Neoantigen_2026"
CLONES = ("9-15", "PN62")
# Failures every canine run on v0.1.5 has, each ignored by lens.canine.ignore_errors.config.
EXPECTED_FAILURES = {"star_index_virus": 2, "starfusion_mm": 2}
# The four expression filters of extravagant_faraday (bundle ensembl-116-107-2's snpEff database).
FILTER_COUNTS = {("9-15", "snvs"): 86, ("9-15", "indels"): 40, ("PN62", "snvs"): 87, ("PN62", "indels"): 40}
# Tumour/normal pairs the corrected step builds on extravagant_faraday's inputs (lenstools b0dad83).
TX_PAIRS = {("9-15", "snv"): 77, ("PN62", "snv"): 78, ("9-15", "indel"): 34, ("PN62", "indel"): 34}
# Distinct identifiers in silly_kirch's MHCflurry tables, all self antigens.
SILLY_KIRCH_IDENTIFIERS = {"9-15": 3, "PN62": 2}
# The self-antigen read count with the 5' UTR offset (lenstools 3c8b2a8, the user's yes on B44): the
# pairs of identifier 49d67e8617a90d0 (CABYR, ENSCAFT00845023893, UTR_BUFFER:85) it keeps, and the
# seven it kept that the stock code dropped, measured on extravagant_faraday's inputs (2026-10-20).
SELF_ID = "49d67e8617a90d0"
SELF_PAIRS = {"9-15": 60, "PN62": 122}
SELF_REGAINED = {"9-15": ("MISSKPRLV",),
                 "PN62": ("ISSKPRLVV", "MISSKPRLV", "VGSEKPLHL", "SSKPRLVVPY", "AVGSEKPLHL", "KAVGSEKPLHL")}
# The median, over those pairs, of the share of reads covering the peptide's origin that carry its
# coding sequence: 0.948 in both clones with the offset, 0.321 (9-15) and 0.281 (PN62) as
# extravagant_faraday published it, 85 nt off (scratch recount of 2026-10-20). 0.9 separates them.
SHARE_COLUMN = "proportion_rna_reads_covering_genomic_origin_with_peptide_cds"
SELF_SHARE = 0.948
SELF_SHARE_LEAST = 0.9
STAR_FILES = (".star_aligned.sorted.bam", ".star_aligned.sorted.bam.bai", ".SJ.out.tab", ".Log.final.out")
TAG = re.compile(r"\((?P<dataset>[^/()]+)/(?P<patient>[^/()]+)/(?P<run>[^/()]+)\)\s*$")


class Signs:
    def __init__(self):
        self.wrong = 0
        self.not_yet = 0

    def say(self, verdict, sign, detail):
        if verdict == "WRONG":
            self.wrong += 1
        elif verdict == "not yet":
            self.not_yet += 1
        print(f"{verdict:8} {sign}: {detail}")

    def check(self, ok, sign, detail):
        self.say("right" if ok else "WRONG", sign, detail)


def process_of(name):
    """The process's own name: the last ':' part of the task name, without its tag."""
    return name.split(" (")[0].split(":")[-1]


def clone_of(name):
    m = TAG.search(name)
    return m.group("patient") if m else None


def read_trace(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def task_dir(work, short_hash):
    found = glob.glob(os.path.join(work, short_hash + "*"))
    return found[0] if len(found) == 1 else None


# --map FROM=TO: read a link whose target begins FROM as though it began TO. The published outputs
# are links that name host paths; a reader who sees the run directory at another path (the RAFT
# assistant's container binds it at /project/raft) passes the pair. Not needed on the host.
PATH_MAP = []


def real(path):
    """The file a chain of links ends at, with --map applied to each target."""
    for _ in range(40):
        if not os.path.islink(path):
            return path
        target = os.readlink(path)
        if not os.path.isabs(target):
            target = os.path.join(os.path.dirname(path), target)
        for src, dst in PATH_MAP:
            if target == src or target.startswith(src.rstrip("/") + "/"):
                target = dst + target[len(src):]
                break
        path = target
    return path


def data_lines(path, skip):
    with open(real(path)) as fh:
        lines = fh.read().splitlines()[skip:]
    return [line for line in lines if line]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dir")
    ap.add_argument("--project", default="lens_01")
    ap.add_argument("--run", help="the run's name in history; the last line's by default")
    ap.add_argument("--map", action="append", default=[], metavar="FROM=TO",
                    help="read a link target beginning FROM as beginning TO; not needed on the host")
    ap.add_argument("--trace", help="the run's trace file; the newest logs/trace-*.txt by default")
    ap.add_argument("--log", help="the run's Nextflow log; logs/.nextflow.log by default")
    ap.add_argument("--outputs", help="the run's published outputs directory; outputs/ by default")
    args = ap.parse_args(argv)
    PATH_MAP[:] = [tuple(m.split("=", 1)) for m in args.map]

    signs = Signs()
    proj = os.path.join(args.run_dir, "projects", args.project)
    logs = os.path.join(proj, "logs")
    work = os.path.join(proj, "work")
    samples = os.path.join(args.outputs or os.path.join(proj, "outputs"), "samples", DATASET)

    history = os.path.join(logs, ".nextflow", "history")
    if not os.path.isfile(history):
        signs.say("WRONG", "history", f"no {history}; no run has been launched in this directory")
        print(f"{signs.wrong} wrong, {signs.not_yet} not yet")
        return 1
    rows = [line.split("\t") for line in data_lines(history, 0)]
    last = rows[-1][2] if rows and len(rows[-1]) > 2 else None
    if args.run and args.run != last and not (args.trace and args.log and args.outputs):
        print(f"note     {args.run} is not the last run ({last}); the trace, log and outputs not named "
              f"with --trace, --log and --outputs are the last run's")
    if args.run:
        rows = [r for r in rows if len(r) > 2 and r[2] == args.run]
    if not rows:
        signs.say("WRONG", "history", f"no run {args.run} in {history}")
        print(f"{signs.wrong} wrong, {signs.not_yet} not yet")
        return 1
    run = rows[-1]
    name, status = run[2], run[3]
    print(f"run {name}, launched {run[0]}, status {status}")
    if status == "-":
        signs.say("not yet", "run ended", "history has no status yet: the run is still going, or was killed")
    else:
        signs.check(status == "OK", "run ended", f"history status {status}")

    log_path = args.log or os.path.join(logs, ".nextflow.log")
    log = ""
    if os.path.isfile(log_path):
        with open(log_path, errors="replace") as fh:
            log = fh.read()
    signs.check("Execution complete -- Goodbye" in log and "Session aborted" not in log,
                "log end", "Execution complete -- Goodbye, no Session aborted" if log else f"no {log_path}")
    signs.check("Execution is retried" not in log, "no retry", "no `Execution is retried` in the log")
    signs.check("Invalid cross-device link" not in log, "publish by hard link",
                "no `Invalid cross-device link` in the log")

    traces = [args.trace] if args.trace else sorted(glob.glob(os.path.join(logs, "trace-*.txt")),
                                                     key=os.path.getmtime)
    if not traces:
        signs.say("WRONG", "trace", f"no trace-*.txt in {logs}")
        print(f"{signs.wrong} wrong, {signs.not_yet} not yet")
        return 1
    trace = read_trace(traces[-1])
    print(f"trace {os.path.basename(traces[-1])}, {len(trace)} tasks")

    failed = {}
    for t in trace:
        if t["status"] == "FAILED":
            failed[process_of(t["name"])] = failed.get(process_of(t["name"]), 0) + 1
    unexpected = {p: n for p, n in failed.items() if p not in EXPECTED_FAILURES}
    signs.check(not unexpected and failed == EXPECTED_FAILURES, "failures",
                "only " + ", ".join(f"{p} x{n}" for p, n in sorted(EXPECTED_FAILURES.items()))
                if not unexpected and failed == EXPECTED_FAILURES
                else "failed: " + (", ".join(f"{p} x{n}" for p, n in sorted(failed.items())) or "none"))

    for proc in ("bcftools_view", "blastp"):
        n = sum(1 for t in trace if process_of(t["name"]) == proc)
        signs.check(n == 0, f"no {proc}", f"{n} {proc} task(s) in the trace")
    for clone in CLONES:
        line = (f"germ_and_som_vars_to_tumor_vars: {DATASET}/{clone}/ar-{clone} names no tumour DNA run (ad-); "
                "its tumour-variant merge is skipped")
        signs.check(line in log, f"merge skipped, {clone}", "the skip line is in the log" if line in log
                    else "the skip line is not in the log")

    for (clone, kind), want in sorted(FILTER_COUNTS.items()):
        path = os.path.join(samples, clone, f"ar-{clone}", "lenstools_filter_expressed_variants",
                            f"{DATASET}-{clone}-ar-{clone}.supplied_som_vars.annot.sfilt.{kind}.expfilt.vcf")
        if not os.path.isfile(real(path)):
            signs.say("WRONG", f"expression filter, {clone} {kind}", f"no {path}")
            continue
        got = sum(1 for line in data_lines(path, 0) if not line.startswith("#"))
        signs.check(got == want, f"expression filter, {clone} {kind}", f"{got} records, {want} expected")

    def tasks(proc, arm=None):
        out = {}
        for t in trace:
            if process_of(t["name"]) != proc or t["status"] not in ("COMPLETED", "CACHED"):
                continue
            if arm and f":{arm}s_to_neos:" not in t["name"]:
                continue
            out[clone_of(t["name"])] = t
        return out

    for (clone, arm), want in sorted(TX_PAIRS.items()):
        t = tasks("lenstools_make_variant_specific_tx_seqs", arm).get(clone)
        sign = f"variant transcript sequences, {clone} {arm}"
        if t is None:
            signs.say("WRONG", sign, "no completed lenstools_make_variant_specific_tx_seqs task")
            continue
        d = task_dir(work, t["hash"])
        tumor = sorted(glob.glob(os.path.join(d, "all_var_tx_seqs", "*.tumor.fa"))) if d else []
        txs = {os.path.basename(p).split(".", 1)[-1].split("_")[0] for p in tumor}
        signs.check(len(tumor) == want, sign,
                    f"{len(tumor)} tumour/normal pairs in {len(txs)} transcripts, {want} pairs expected "
                    f"(task {t['hash']})")

    for proc in ("lenstools_make_snv_peptides_context", "lenstools_make_indel_peptides_context"):
        done = tasks(proc)
        for clone in CLONES:
            signs.check(clone in done, f"{proc}, {clone}",
                        f"task {done[clone]['hash']} {done[clone]['status']}" if clone in done
                        else "no completed task")

    for clone in CLONES:
        run_out = os.path.join(samples, clone, f"ar-{clone}")
        table = os.path.join(run_out, "mhcflurry", f"{DATASET}-{clone}-ar-{clone}.mhcflurry.version.csv")
        uncut = os.path.join(run_out, "mhcflurry", f"{DATASET}-{clone}-ar-{clone}.annot.pmhcs.tsv")
        if not os.path.isfile(real(table)):
            signs.say("WRONG", f"MHCflurry table, {clone}", f"no {table}")
            continue
        rows = data_lines(table, 2)  # line 1 is the version, line 2 the header
        ids = {r.split(",")[0] for r in rows}
        base = SILLY_KIRCH_IDENTIFIERS[clone]
        signs.check(len(ids) > base, f"MHCflurry table, {clone}",
                    f"{len(rows)} rows, {len(ids)} identifiers; silly_kirch had {base}, all self antigens")
        if not os.path.isfile(real(uncut)):
            signs.say("WRONG", f"uncut pair table, {clone}", f"no {uncut}")
        else:
            n = len(data_lines(uncut, 1))
            signs.check(not os.path.islink(uncut) and n == len(rows), f"uncut pair table, {clone}",
                        f"{n} rows{', a link' if os.path.islink(uncut) else ', a regular file'}; "
                        f"the MHCflurry table has {len(rows)}")
        counterparts = os.path.join(run_out, "mhcflurry", "agretopicity_counterparts",
                                    os.path.basename(table))
        if not os.path.isfile(real(counterparts)):
            signs.say("WRONG", f"counterparts' MHCflurry table, {clone}", f"no {counterparts}")
        else:
            n = len(data_lines(counterparts, 2))
            signs.check(real(counterparts) != real(table), f"counterparts' MHCflurry table, {clone}",
                        f"{n} rows in mhcflurry/agretopicity_counterparts/, apart from the main table")

    for clone in CLONES:
        path = os.path.join(samples, clone, f"ar-{clone}", "lenstools_get_self_peptide_read_count",
                            f"{DATASET}-{clone}-ar-{clone}.peptide_read_counts.self.tsv")
        sign = f"self-antigen read count, {clone}"
        if not os.path.isfile(real(path)):
            signs.say("WRONG", sign, f"no {path}")
            continue
        header = data_lines(path, 0)[0].split("\t")
        rows = [r.split("\t") for r in data_lines(path, 1) if r.split("\t")[0] == SELF_ID]
        peps = [r[1] for r in rows]
        lost = [p for p in SELF_REGAINED[clone] if p not in peps]
        signs.check(len(peps) == SELF_PAIRS[clone] and not lost, sign,
                    f"{len(peps)} pairs of {SELF_ID}, {SELF_PAIRS[clone]} expected; "
                    + (f"the {len(SELF_REGAINED[clone])} the 5' UTR offset keeps are there" if not lost
                       else "missing: " + ", ".join(lost)))
        sign = f"self-antigen read share, {clone}"
        if SHARE_COLUMN not in header or not rows:
            signs.say("WRONG", sign, f"no {SHARE_COLUMN} column or no {SELF_ID} row in {path}")
            continue
        share = statistics.median(float(r[header.index(SHARE_COLUMN)]) for r in rows)
        signs.check(share >= SELF_SHARE_LEAST, sign,
                    f"median {share:.3f} over the {len(rows)} pairs of {SELF_ID}; about {SELF_SHARE:.2f} "
                    f"expected with the 5' UTR offset, at least {SELF_SHARE_LEAST}")

    reports = tasks("lenstools_make_lens_report")
    for clone in CLONES:
        signs.check(clone in reports, f"report stage, {clone}",
                    f"lenstools_make_lens_report {reports[clone]['hash']} {reports[clone]['status']}"
                    if clone in reports else "no completed lenstools_make_lens_report task")

    sorts = tasks("star_samtools_sort")
    for clone in CLONES:
        folder = os.path.join(samples, clone, f"ar-{clone}", "star_alignments")
        sign = f"star_alignments, {clone}"
        prefix = f"{DATASET}-{clone}-ar-{clone}"
        missing = [s for s in STAR_FILES if not os.path.isfile(os.path.join(folder, prefix + s))]
        if missing:
            signs.say("WRONG", sign, f"{len(STAR_FILES) - len(missing)} of 4 files in {folder}")
            continue
        single = [s for s in STAR_FILES if os.stat(os.path.join(folder, prefix + s)).st_nlink < 2]
        bam = os.path.join(folder, prefix + STAR_FILES[0])
        same = None
        t = sorts.get(clone)
        d = task_dir(work, t["hash"]) if t else None
        if d and os.path.isfile(os.path.join(d, prefix + STAR_FILES[0])):
            same = os.stat(os.path.join(d, prefix + STAR_FILES[0])).st_ino == os.stat(bam).st_ino
        signs.check(not single and same is True, sign,
                    "4 files, each with link count 2 or more; the BAM is star_samtools_sort's own"
                    if not single and same is True else
                    f"link count 1: {', '.join(single) or 'none'}; BAM is the sort task's own: {same}")

    caps = sorted(glob.glob(os.path.join(args.run_dir, "provenance", args.project, f"{name}-*", "SHA256SUMS")))
    if caps:
        signs.say("right", "provenance capture", os.path.dirname(caps[-1]))
    else:
        signs.say("not yet", "provenance capture",
                  f"no provenance/{args.project}/{name}-*/; run capture_run_provenance.sh with --outputs")

    print(f"{signs.wrong} wrong, {signs.not_yet} not yet")
    return 1 if signs.wrong else 0


if __name__ == "__main__":
    sys.exit(main())
