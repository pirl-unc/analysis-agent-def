#!/usr/bin/env python3
"""Check, before a run, that each sample sheet row finds exactly its two FASTQ files the way LENS will.

LENS's first step, prepare_fastqs (modules/utilities/utilities.nf at lens-v1.9.2), takes each
row's File_Prefix and collects every file whose name begins with it and ends in .fastq.gz,
.fq.gz, .fastq or .fq, under the project's inputs/fastqs and then RAFT's global inputs/fastqs,
following links and keeping the first file of each name. It reads what follows the prefix as a
read token (_R1_001, _R1, _read1, reads1, _1, ...) and needs exactly one read 1 and one read 2
per token. A file that does not resolve is skipped without a word, and a missing file stops the
run only once the first task starts. This applies the same rules here, and adds what LENS does
not check: that no file is claimed by two rows, that every link resolves, that the directory
each file resolves into is bound into the containers by mounts.config, and, if given, that
each file's SHA-256 is the recorded one.

    python3 tools/fastq_placement_check.py --sheet SAMPLES.tsv --dir PROJECT_FASTQS --dir RAFT_FASTQS \
        [--mounts mounts.config] [--sha256 RECORDED.sha256]

--dir is given in LENS's search order. Prints one line per row and file, then `N failure(s)`,
and exits 1 if there is any. Reads and writes nothing else. Standard library only; runs under
Python 3.9 (the host's) and later.
"""
import argparse
import csv
import hashlib
import os
import re
import sys

FASTQ_EXTENSIONS = (".fastq.gz", ".fq.gz", ".fastq", ".fq")
# The four read-token patterns of prepare_fastqs, in its order, applied to what follows the prefix.
READ_PATTERNS = (
    re.compile(r"^(?P<key>.*)_R(?P<read>[12])(?:_(?P<chunk>[0-9]+))?$"),
    re.compile(r"^(?P<key>.*)_read(?P<read>[12])(?:_(?P<chunk>[0-9]+))?$"),
    re.compile(r"^(?P<key>.*)reads(?P<read>[12])(?:_fixed)?$"),
    re.compile(r"^(?P<key>.*)_(?P<read>[12])$"),
)
MISSING_PREFIX = {"", "NA", "Null", "null"}


def strip_extension(name):
    for ext in FASTQ_EXTENSIONS:
        if name.endswith(ext):
            return name[:-len(ext)]
    return None


def classify(prefix, name):
    """(key, read) for a paired file name of this prefix, as prepare_fastqs reads it, or None."""
    core = strip_extension(name)
    if core is None or not core.startswith(prefix) or core == prefix:
        return None
    for pattern in READ_PATTERNS:
        match = pattern.fullmatch(core[len(prefix):])
        if match:
            return match.group("key"), int(match.group("read"))
    return None


def walk(root):
    """Every FASTQ-named entry under root, following links: [(name, path)], links that resolve or not."""
    found = []
    if not root or not os.path.isdir(root):
        return found
    for current, _dirs, files in os.walk(root, followlinks=True):
        for name in files:
            if any(name.endswith(ext) for ext in FASTQ_EXTENSIONS):
                found.append((name, os.path.join(current, name)))
    return sorted(found)


def candidates(prefix, roots):
    """The files prepare_fastqs would collect for prefix, and the entries it would skip silently."""
    chosen, dangling, seen = [], [], set()
    for root in roots:
        for name, path in walk(root):
            if not name.startswith(prefix):
                continue
            if not os.path.isfile(path):
                dangling.append(path)
                continue
            if name in seen:
                continue
            seen.add(name)
            chosen.append(path)
    return chosen, dangling


def select(prefix, files):
    """{'r1': path, 'r2': path} or (None, reason), by the selection rules of prepare_fastqs."""
    if not files:
        return None, "no file begins with this prefix"
    single = [f for f in files if os.path.basename(f) in {prefix + e for e in FASTQ_EXTENSIONS}]
    paired = {}
    for path in files:
        hit = classify(prefix, os.path.basename(path))
        if hit:
            paired.setdefault(hit[0], {1: [], 2: []})[hit[1]].append(path)
    if paired and single:
        return None, "both a single-end file and paired files"
    if not paired:
        return None, "no file name carries a read token LENS accepts"
    if len(paired) > 1:
        return None, "files of %d read-token groups (%s), which LENS would concatenate" % (
            len(paired), ", ".join(repr(k) for k in sorted(paired)))
    group = next(iter(paired.values()))
    if len(group[1]) != 1 or len(group[2]) != 1:
        return None, "read 1 files %s, read 2 files %s: LENS needs exactly one of each" % (
            [os.path.basename(p) for p in group[1]], [os.path.basename(p) for p in group[2]])
    return {"r1": group[1][0], "r2": group[2][0]}, None


def read_mounts(path):
    with open(path, encoding="utf8") as fo:
        return [p.strip() for p in fo.read().strip().split(",") if p.strip()]


def is_bound(real, mounts):
    return any(real == m or real.startswith(m.rstrip("/") + "/") for m in mounts)


def read_sha256(path):
    """{file name: sha256} from sha256sum output."""
    recorded = {}
    with open(path, encoding="utf8") as fo:
        for line in fo:
            if line.strip():
                digest, name = line.split(None, 1)
                recorded[os.path.basename(name.strip().lstrip("*"))] = digest.lower()
    return recorded


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fo:
        for block in iter(lambda: fo.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sheet", required=True, help="the sample sheet the run reads")
    ap.add_argument("--dir", action="append", required=True, dest="dirs",
                    help="a FASTQ directory, in LENS's search order: the project's, then RAFT's")
    ap.add_argument("--mounts", help="the project's workflow/mounts.config")
    ap.add_argument("--sha256", help="recorded checksums, sha256sum format, by file name")
    args = ap.parse_args(argv)

    failures = []
    with open(args.sheet, encoding="utf8", newline="") as fo:
        rows = list(csv.DictReader(fo, delimiter="\t"))
    for column in ("Patient_Name", "Run_Name", "Dataset", "File_Prefix"):
        if rows and column not in rows[0]:
            failures.append("the sheet has no %s column" % column)
    mounts = read_mounts(args.mounts) if args.mounts else None
    recorded = read_sha256(args.sha256) if args.sha256 else None
    claimed = {}
    for row in rows if not failures else []:
        prefix = (row.get("File_Prefix") or "").strip()
        label = "%s/%s" % (row["Patient_Name"], row["Run_Name"])
        if prefix in MISSING_PREFIX:
            failures.append("%s: no File_Prefix" % label)
            continue
        files, dangling = candidates(prefix, args.dirs)
        for path in dangling:
            failures.append("%s: %s does not resolve; LENS would skip it without a word" % (label, path))
        picked, reason = select(prefix, files)
        if picked is None:
            failures.append("%s: prefix %s: %s" % (label, prefix, reason))
            continue
        target = "%s-%s-%s" % (row["Dataset"], row["Patient_Name"], row["Run_Name"])
        for read in ("r1", "r2"):
            path = picked[read]
            real = os.path.realpath(path)
            size = os.path.getsize(real)
            print("ok %s %s: %s -> %s (%d bytes); LENS writes %s_%s.fastq.gz" % (
                label, read.upper(), path, real, size, target, read[1]))
            if real in claimed:
                failures.append("%s: %s is also taken by %s" % (label, real, claimed[real]))
            claimed[real] = label
            if mounts is not None and not is_bound(real, mounts):
                failures.append("%s: %s is in %s, which mounts.config does not bind into the containers"
                                % (label, real, os.path.dirname(real)))
            if recorded is not None:
                name = os.path.basename(real)
                if name not in recorded:
                    failures.append("%s: no recorded SHA-256 for %s" % (label, name))
                elif sha256(real) != recorded[name]:
                    failures.append("%s: %s does not have its recorded SHA-256" % (label, name))
                else:
                    print("ok %s %s: SHA-256 %s as recorded" % (label, read.upper(), recorded[name]))
    for failure in failures:
        print("FAIL " + failure)
    print("%d failure(s)" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
