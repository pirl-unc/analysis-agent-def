#!/usr/bin/env python3
"""Check that every sequence region a GTF names exists in a FASTA index.

A GTF names sequence regions in column 1 but does not state their lengths, so the
length half of the check is the strongest one a GTF allows: no feature may end past
the length the FASTA index (.fai) gives that region. A region the GTF names and the
index lacks, or a feature ending past its region's indexed length, is a mismatch.

    python3 tools/gtf_seqregion_check.py ANNOTATION.gtf.gz GENOME.fa.fai

Prints a summary and every mismatch, and exits 1 if there is any. Reads both files
and writes nothing. Runs in the agent image, on reference files bound into it, and uses
only the standard library.
"""
import argparse
import gzip
import sys


def read_fai(path):
    """Return {name: length} from a samtools-style FASTA index."""
    lengths = {}
    with open(path, encoding="utf8") as fo:
        for line in fo:
            if line.strip():
                name, length = line.split("\t")[:2]
                lengths[name] = int(length)
    return lengths


def read_gtf_extents(path):
    """Return ({region: (feature_count, max_end)}, header_lines) for a GTF, gzipped or not."""
    opener = gzip.open if path.endswith(".gz") else open
    extents, header = {}, []
    with opener(path, "rt", encoding="utf8") as fo:
        for line in fo:
            if line.startswith("#"):
                header.append(line.rstrip("\n"))
                continue
            fields = line.split("\t", 6)
            if len(fields) < 5:
                continue
            region, end = fields[0], int(fields[4])
            count, max_end = extents.get(region, (0, 0))
            extents[region] = (count + 1, max(max_end, end))
    return extents, header


def compare(extents, lengths):
    """Return (missing, overrun): regions absent from the index, and regions with a feature past their length."""
    missing = sorted(r for r in extents if r not in lengths)
    overrun = sorted((r, extents[r][1], lengths[r]) for r in extents
                     if r in lengths and extents[r][1] > lengths[r])
    return missing, overrun


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("gtf")
    ap.add_argument("fai")
    args = ap.parse_args(argv)
    lengths = read_fai(args.fai)
    extents, header = read_gtf_extents(args.gtf)
    missing, overrun = compare(extents, lengths)
    for line in header:
        print(f"header: {line}")
    print(f"GTF regions: {len(extents)}; features: {sum(c for c, _ in extents.values())}")
    print(f"index regions: {len(lengths)}; index regions the GTF does not name: "
          f"{len(set(lengths) - set(extents))}")
    print(f"GTF regions absent from the index: {len(missing)}")
    for r in missing:
        print(f"  missing: {r}")
    print(f"GTF regions with a feature past the indexed length: {len(overrun)}")
    for r, end, length in overrun:
        print(f"  overrun: {r} feature end {end} > indexed length {length}")
    return 1 if missing or overrun else 0


if __name__ == "__main__":
    sys.exit(main())
